# run.py (코드 내용)
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from caravan_share.src.main import app 

if __name__ == '__main__':
    print("=" * 50)
    print("⭐ CaravanShare 로컬 서버 시작 ⭐")
    print(f"🌍 접속 주소: http://127.0.0.1:5000")
    print("=" * 50)
    app.run(debug=True, port=5000)