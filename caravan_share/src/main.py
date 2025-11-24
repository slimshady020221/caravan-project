import sys
import os
import tempfile
from flask import Flask, render_template, request, redirect, url_for, session, flash
from decimal import Decimal
from datetime import datetime, date
from authlib.integrations.flask_client import OAuth
import requests as req
from werkzeug.security import generate_password_hash, check_password_hash 
from sqlalchemy.exc import IntegrityError
from werkzeug.utils import secure_filename 
from dotenv import load_dotenv 

# [DB 모델 및 리포지토리]
from caravan_share.src.models.db_models import db, UserModel, CaravanModel, ReservationModel, InquiryModel
from caravan_share.src.repositories.sql_repository import SQLRepository

current_dir = os.path.dirname(os.path.abspath(__file__))
sys.path.append(current_dir)

# ---------------------------------------------------------
# [환경 변수 로드 수정] .env 파일을 정확히 찾도록 수정
# ---------------------------------------------------------
# 1. 우선 현재 실행 위치(run.py가 있는 곳)에서 찾습니다.
project_root = os.getcwd()
env_path = os.path.join(project_root, '.env')

# 2. 만약 없으면, main.py 기준으로 2단계 위(src -> caravan_share -> project)를 찾습니다.
if not os.path.exists(env_path):
    # main.py가 src 폴더 안에 있다고 가정
    project_root = os.path.abspath(os.path.join(current_dir, '..', '..'))
    env_path = os.path.join(project_root, '.env')

# 로드 시도 및 결과 출력
if os.path.exists(env_path):
    print(f"✅ .env 파일을 찾았습니다: {env_path}")
    load_dotenv(env_path)
else:
    print(f"❌ .env 파일을 찾을 수 없습니다! 경로: {env_path}")

# ---------------------------------------------------------
# [Client Keys] 보안을 위해 실제 키는 제거되었습니다.
# 실행 시 본인의 API 키를 입력하거나 .env 파일을 사용하세요.
# ---------------------------------------------------------
GOOGLE_CLIENT_ID = ''
GOOGLE_CLIENT_SECRET = ''
KAKAO_CLIENT_ID = ''
NAVER_CLIENT_ID = ''
NAVER_CLIENT_SECRET = ''
# ---------------------------------------------------------

app = Flask(__name__, template_folder='web/templates', static_folder='web/static')
app.secret_key = 'secret_key_for_caravan_share'

# [DB 설정] - 로컬 SQLite 사용 (임시 폴더 사용으로 권한 문제 해결)
db_path = os.path.join(tempfile.gettempdir(), 'caravan_site.db')
app.config['SQLALCHEMY_DATABASE_URI'] = f'sqlite:///{db_path}'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
db.init_app(app)

# [파일 업로드 설정]
UPLOAD_FOLDER = os.path.join(current_dir, 'web/static/images')
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif'}
if not os.path.exists(UPLOAD_FOLDER):
    os.makedirs(UPLOAD_FOLDER)
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER

# OAuth 설정
oauth = OAuth(app)
oauth.register(
    name='google', client_id=GOOGLE_CLIENT_ID, client_secret=GOOGLE_CLIENT_SECRET,
    server_metadata_url='https://accounts.google.com/.well-known/openid-configuration',
    client_kwargs={'scope': 'openid email profile'}
)
oauth.register(
    name='kakao', client_id=KAKAO_CLIENT_ID, client_secret='',
    access_token_url='https://kauth.kakao.com/oauth/token', authorize_url='https://kauth.kakao.com/oauth/authorize',
    api_base_url='https://kapi.kakao.com/', client_kwargs={'scope': 'profile_nickname account_email'},
)
oauth.register(
    name='naver', client_id=NAVER_CLIENT_ID, client_secret=NAVER_CLIENT_SECRET,
    access_token_url='https://nid.naver.com/oauth2.0/token', authorize_url='https://nid.naver.com/oauth2.0/authorize',
    api_base_url='https://openapi.naver.com/', client_kwargs={'scope': 'profile,email'},
)

repo = SQLRepository(app)

def initialize_database():
    with app.app_context():
        if UserModel.query.count() == 0:
            hashed_password = generate_password_hash("pw") 
            admin_user = UserModel(name="관리자", email="test@test.com", password=hashed_password, balance=Decimal(1000000), is_host=True)
            repo.save_user(admin_user)

            c1 = CaravanModel(host_id=1, name="고요한 숲속의 쉼터", location="강원도 양양", price_per_day=Decimal("120000"), max_people=4, image_filename="caravan-1.jpg")
            c2 = CaravanModel(host_id=1, name="바다가 보이는 오션뷰", location="제주도 서귀포", price_per_day=Decimal("150000"), max_people=2, image_filename="caravan-2.jpg")
            c3 = CaravanModel(host_id=1, name="별이 쏟아지는 캠핑카", location="경기도 가평", price_per_day=Decimal("180000"), max_people=6, image_filename="caravan-3.jpg")
            c4 = CaravanModel(host_id=1, name="계곡 옆 아늑한 카라반", location="지리산", price_per_day=Decimal("100000"), max_people=3, image_filename="caravan-4.jpg")
            repo.save_caravan(c1)
            repo.save_caravan(c2)
            repo.save_caravan(c3)
            repo.save_caravan(c4)

initialize_database()

def get_current_user():
    user_id = session.get('user_id')
    if user_id:
        return repo.find_user_by_id(user_id)
    return None

def create_reservation_logic(user_id: int, caravan_id: int, start_date: date, end_date: date) -> ReservationModel:
    user = repo.find_user_by_id(user_id)
    caravan = repo.find_caravan_by_id(caravan_id)

    if not user or not caravan:
        raise Exception("사용자 또는 카라반을 찾을 수 없습니다.")

    if start_date >= end_date:
        raise ValueError("체크아웃 날짜는 체크인 날짜보다 뒤여야 합니다.")

    if repo.find_conflicting_reservation(caravan_id, start_date, end_date):
        raise ValueError("해당 날짜에 이미 예약이 있습니다.")

    days = (end_date - start_date).days
    total_price = caravan.price_per_day * Decimal(days)

    if user.balance < total_price:
        raise ValueError(f"잔액 부족! 잔액: {user.balance}, 필요: {total_price}")
    
    user.balance -= total_price
    db.session.add(user)
    
    reservation = ReservationModel(
        user_id=user_id,
        caravan_id=caravan_id,
        start_date=start_date,
        end_date=end_date,
        total_price=total_price,
        status="confirmed"
    )
    return repo.save_reservation(reservation)

def allowed_file(filename):
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

# --- [Routes] ---

@app.route('/')
def index():
    location = request.args.get('location')
    max_people = request.args.get('max_people', type=int)
    if max_people is None:
        max_people = 0

    if location or max_people > 0:
        caravans = repo.search_caravans(location, max_people)
    else:
        caravans = repo.find_all_caravans()

    return render_template('index.html', caravans=caravans, user=get_current_user(), request=request)

@app.route('/signup', methods=['GET', 'POST'])
def signup():
    if request.method == 'POST':
        username = request.form.get('username')
        email = request.form.get('email')
        password = request.form.get('password')
        
        if repo.find_user_by_email(email):
            flash('이미 가입된 이메일입니다.', 'error')
            return redirect(url_for('signup'))
        
        hashed_password = generate_password_hash(password) 
        new_user = UserModel(name=username, email=email, password=hashed_password, balance=Decimal(1000000))
        repo.save_user(new_user)
        
        return redirect(url_for('login'))
    return render_template('signup.html', user=get_current_user())

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form.get('email')
        password = request.form.get('password')
        user = repo.find_user_by_email(email)
        
        if user and check_password_hash(user.password, password):
            session['user_id'] = user.id
            flash(f'{user.name}님 환영합니다!', 'success')
            return redirect(url_for('index'))
        else:
            flash('아이디/비번 오류', 'error')
            return redirect(url_for('login'))
    return render_template('login.html', user=get_current_user())

@app.route('/logout')
def logout():
    session.pop('user_id', None)
    return redirect(url_for('index'))

# --- [Social Login Routes] ---

@app.route('/login/google')
def google_login():
    redirect_uri = url_for('google_callback', _external=True)
    return oauth.google.authorize_redirect(redirect_uri)

@app.route('/login/google/callback')
def google_callback():
    token = oauth.google.authorize_access_token()
    user_info = token['userinfo']
    email = user_info['email']
    name = user_info.get('name', 'Google User')
    
    user = repo.find_user_by_email(email)
    if not user:
        new_user = UserModel(name=name, email=email, password="google_social_login", balance=Decimal(1000000))
        user = repo.save_user(new_user)
    
    session['user_id'] = user.id
    return redirect(url_for('index'))

@app.route('/login/kakao')
def kakao_login():
    redirect_uri = url_for('kakao_callback', _external=True)
    return oauth.kakao.authorize_redirect(redirect_uri)

@app.route('/login/kakao/callback')
def kakao_callback():
    token = oauth.kakao.authorize_access_token()
    
    resp = req.get(
        'https://kapi.kakao.com/v2/user/me',
        headers={'Authorization': f"Bearer {token['access_token']}"}
    )
    resp.raise_for_status()
    user_info = resp.json()
    
    kakao_account = user_info.get('kakao_account', {})
    email = kakao_account.get('email')
    name = kakao_account.get('profile', {}).get('nickname', 'Kakao User')

    if not email:
        flash('카카오 계정 설정에서 이메일 제공에 동의해야 합니다.', 'error')
        return redirect(url_for('signup'))
    
    user = repo.find_user_by_email(email)
    if not user:
        new_user = UserModel(name=name, email=email, password="kakao_social_login", balance=Decimal(1000000))
        repo.save_user(new_user)

    session['user_id'] = user.id
    return redirect(url_for('index'))

@app.route('/login/naver')
def naver_login():
    redirect_uri = url_for('naver_callback', _external=True)
    return oauth.naver.authorize_redirect(redirect_uri)

@app.route('/login/naver/callback')
def naver_callback():
    token = oauth.naver.authorize_access_token()
    
    resp = req.get(
        'https://openapi.naver.com/v1/nid/me',
        headers={'Authorization': f"Bearer {token['access_token']}"}
    )
    resp.raise_for_status()
    user_data = resp.json().get('response', {})
    
    email = user_data.get('email')
    name = user_data.get('name', user_data.get('nickname', 'Naver User'))

    if not email:
        flash('네이버 계정 설정에서 이메일 제공에 동의해야 합니다.', 'error')
        return redirect(url_for('signup'))
    
    user = repo.find_user_by_email(email)
    if not user:
        new_user = UserModel(name=name, email=email, password="naver_social_login", balance=Decimal(1000000))
        repo.save_user(new_user)

    session['user_id'] = user.id
    return redirect(url_for('index'))

# --- [Core App Routes] ---

@app.route('/caravan/<int:caravan_id>')
def caravan_detail(caravan_id):
    caravan = repo.find_caravan_by_id(caravan_id)
    if not caravan: return "Not Found", 404
    return render_template('detail.html', caravan=caravan, user=get_current_user())

@app.route('/book/<int:caravan_id>', methods=['POST'])
def book_caravan(caravan_id):
    user = get_current_user()
    if not user: 
        flash('로그인 후 예약이 가능합니다.', 'error')
        return redirect(url_for('login'))
        
    try:
        s_date = datetime.strptime(request.form['start_date'], '%Y-%m-%d').date()
        e_date = datetime.strptime(request.form['end_date'], '%Y-%m-%d').date()
        
        create_reservation_logic(user.id, caravan_id, s_date, e_date)
        
        flash('예약이 성공적으로 완료되었습니다!', 'success')
        return redirect(url_for('my_bookings'))
    except ValueError as e:
        flash(f'예약 실패: {e}', 'error')
        return redirect(url_for('caravan_detail', caravan_id=caravan_id))
    except Exception as e:
        flash(f'예약 에러가 발생했습니다: {e}', 'error')
        return redirect(url_for('caravan_detail', caravan_id=caravan_id))

@app.route('/my_bookings')
def my_bookings():
    user = get_current_user()
    if not user: 
        flash('로그인 후 예약 내역을 확인해 주세요.', 'error')
        return redirect(url_for('login'))
    
    bookings = repo.find_reservations_by_user(user.id)
    
    result = []
    for res in bookings:
        caravan = repo.find_caravan_by_id(res.caravan_id)
        result.append({'reservation': res, 'caravan': caravan})

    return render_template('my_bookings.html', bookings=result, user=user)

@app.route('/cancel/<int:reservation_id>', methods=['POST'])
def cancel_booking(reservation_id):
    repo.delete_reservation(reservation_id)
    flash('예약이 성공적으로 취소되었습니다.', 'info')
    return redirect(url_for('my_bookings'))

# --- [Host CRUD Routes] ---

@app.route('/user/become_host', methods=['POST'])
def become_host():
    user = get_current_user()
    if not user:
        return redirect(url_for('login'))
    
    user.is_host = True
    db.session.add(user)
    db.session.commit()
    flash('호스트로 전환되었습니다! 대시보드를 확인하세요.', 'success')
    return redirect(url_for('host_dashboard')) 

@app.route('/host/dashboard')
def host_dashboard():
    user = get_current_user()
    if not user or not user.is_host:
        flash('호스트만 접근할 수 있습니다.', 'error')
        return redirect(url_for('index'))
    
    my_caravans = CaravanModel.query.filter_by(host_id=user.id).all()
    
    return render_template('host_dashboard.html', user=user, caravans=my_caravans)

@app.route('/host/caravan/new', methods=['GET', 'POST'])
def host_caravan_form():
    user = get_current_user()
    if not user or not user.is_host:
        flash('호스트만 카라반을 등록할 수 있습니다.', 'error')
        return redirect(url_for('index'))
    
    caravan = None
    
    if request.method == 'POST':
        try:
            caravan_name = request.form['name']
            location = request.form['location']
            price_per_day = Decimal(request.form['price_per_day'])
            max_people = int(request.form['max_people'])

            file = request.files.get('image')
            image_filename = None
            
            if file and allowed_file(file.filename):
                filename = secure_filename(file.filename)
                
                if not os.path.exists(app.config['UPLOAD_FOLDER']):
                    os.makedirs(app.config['UPLOAD_FOLDER'])
                    
                file_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
                file.save(file_path)
                image_filename = filename
            
            new_caravan = CaravanModel(
                host_id=user.id, name=caravan_name, location=location, 
                price_per_day=price_per_day, max_people=max_people, 
                status='available', image_filename=image_filename
            )
            repo.save_caravan(new_caravan)
            flash('카라반이 성공적으로 등록되었습니다!', 'success')
            return redirect(url_for('host_dashboard'))
        except Exception as e:
            db.session.rollback()
            flash(f'카라반 등록 오류: {e}', 'error')
            return redirect(request.url)

    return render_template('host_caravan_form.html', user=user, caravan=caravan)

@app.route('/host/caravan/edit/<int:caravan_id>', methods=['GET', 'POST'])
def host_caravan_edit(caravan_id):
    user = get_current_user()
    if not user or not user.is_host:
        flash('호스트만 카라반을 수정할 수 있습니다.', 'error')
        return redirect(url_for('index'))

    caravan = CaravanModel.query.get_or_404(caravan_id)
    if caravan.host_id != user.id:
        flash('수정 권한이 없습니다.', 'error')
        return redirect(url_for('host_dashboard'))

    if request.method == 'POST':
        try:
            file = request.files.get('image')
            if file and allowed_file(file.filename):
                if caravan.image_filename and os.path.exists(os.path.join(app.config['UPLOAD_FOLDER'], caravan.image_filename)):
                    os.remove(os.path.join(app.config['UPLOAD_FOLDER'], caravan.image_filename))
                        
                filename = secure_filename(file.filename)
                file_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
                file.save(file_path)
                caravan.image_filename = filename
            
            caravan.name = request.form['name']
            caravan.location = request.form['location']
            caravan.price_per_day = Decimal(request.form['price_per_day'])
            caravan.max_people = int(request.form['max_people'])
            
            repo.save_caravan(caravan) 
            flash('카라반 정보가 성공적으로 업데이트되었습니다!', 'success')
            return redirect(url_for('host_dashboard'))
        except Exception as e:
            db.session.rollback()
            flash(f'수정 오류: {e}', 'error')
            return redirect(request.url)

    return render_template('host_caravan_form.html', user=user, caravan=caravan)


@app.route('/host/caravan/delete/<int:caravan_id>', methods=['POST'])
def host_caravan_delete(caravan_id):
    user = get_current_user()
    if not user or not user.is_host:
        flash('호스트만 카라반을 삭제할 수 있습니다.', 'error')
        return redirect(url_for('index'))

    caravan = CaravanModel.query.get_or_404(caravan_id)
    if caravan.host_id != user.id:
        flash('삭제 권한이 없습니다.', 'error')
        return redirect(url_for('host_dashboard'))
    
    try:
        if caravan.image_filename and os.path.exists(os.path.join(app.config['UPLOAD_FOLDER'], caravan.image_filename)):
            os.remove(os.path.join(app.config['UPLOAD_FOLDER'], caravan.image_filename))
            
        db.session.delete(caravan)
        db.session.commit()
        flash('카라반이 성공적으로 삭제되었습니다.', 'success')
        return redirect(url_for('host_dashboard'))
    except IntegrityError as e:
        db.session.rollback()
        flash('삭제 오류: 이 카라반에 예약이 존재하여 삭제할 수 없습니다.', 'error')
        return redirect(url_for('host_dashboard'))
    except Exception as e:
        db.session.rollback()
        flash(f'삭제 오류: {e}', 'error')
        return redirect(url_for('host_dashboard'))


# --- [Customer Service Routes] ---

@app.route('/inquiry/new', methods=['GET', 'POST'])
def new_inquiry():
    user = get_current_user()
    if not user: return redirect(url_for('login'))

    if request.method == 'POST':
        title = request.form.get('title')
        content = request.form.get('content')
        
        new_inquiry = InquiryModel(
            user_id=user.id,
            title=title,
            content=content,
            status='pending'
        )
        repo.save_inquiry(new_inquiry)
        flash('문의가 성공적으로 접수되었습니다.', 'success')
        return redirect(url_for('inquiry_list'))

    return render_template('inquiry_form.html', user=user)

@app.route('/inquiry/list')
def inquiry_list():
    user = get_current_user()
    if not user: return redirect(url_for('login'))
    
    if user.is_host:
        inquiries = repo.find_all_inquiries() 
    else:
        inquiries = repo.find_inquiries_by_user(user.id)

    return render_template('inquiry_list.html', user=user, inquiries=inquiries)

@app.route('/inquiry/detail/<int:inquiry_id>')
def inquiry_detail(inquiry_id):
    user = get_current_user()
    if not user: return redirect(url_for('login'))
    
    inquiry = InquiryModel.query.get_or_404(inquiry_id)
    
    if not user.is_host and inquiry.user_id != user.id:
        flash('접근 권한이 없습니다.', 'error')
        return redirect(url_for('inquiry_list'))
        
    return render_template('inquiry_detail.html', user=user, inquiry=inquiry)

@app.route('/inquiry/reply/<int:inquiry_id>', methods=['POST'])
def inquiry_reply(inquiry_id):
    user = get_current_user()
    if not user or not user.is_host:
        flash('호스트만 답변할 수 있습니다.', 'error')
        return redirect(url_for('index'))

    reply_content = request.form.get('reply_content')
    inquiry = InquiryModel.query.get_or_404(inquiry_id)

    inquiry.reply_content = reply_content
    inquiry.status = 'replied'
    
    db.session.commit()
    flash('답변이 등록되었습니다.', 'success')
    return redirect(url_for('inquiry_detail', inquiry_id=inquiry_id))

if __name__ == '__main__':
    with app.app_context():
        db.create_all() 
        if not UserModel.query.filter_by(email='test@test.com').first():
            initialize_database()

    app.run(debug=True, port=5000)