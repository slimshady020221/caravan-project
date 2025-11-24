from typing import List, Optional
from datetime import date
from sqlalchemy import and_, or_ 
# [CRITICAL FIX] 절대 경로 import로 변경
from caravan_share.src.models.db_models import db, UserModel, CaravanModel, ReservationModel, InquiryModel

class SQLRepository:
    def __init__(self, app):
        with app.app_context():
            db.create_all() 

    # User 관련
    def find_user_by_id(self, user_id: int) -> Optional[UserModel]:
        return db.session.get(UserModel, user_id)

    def find_user_by_email(self, email: str) -> Optional[UserModel]:
        return UserModel.query.filter_by(email=email).first()

    def save_user(self, user: UserModel) -> UserModel:
        db.session.add(user)
        db.session.commit()
        return user
    
    # 검색 기능
    def search_caravans(self, location: str, max_people: int) -> List[CaravanModel]:
        query = CaravanModel.query
        
        if location:
            query = query.filter(
                or_(
                    CaravanModel.location.like(f'%{location}%'),
                    CaravanModel.name.like(f'%{location}%')
                )
            )
            
        if max_people:
            query = query.filter(CaravanModel.max_people >= max_people)
            
        return query.all()

    # Caravan 관련
    def find_caravan_by_id(self, caravan_id: int) -> Optional[CaravanModel]:
        return db.session.get(CaravanModel, caravan_id)

    def find_all_caravans(self) -> List[CaravanModel]:
        return CaravanModel.query.all()
    
    def save_caravan(self, caravan: CaravanModel):
        db.session.add(caravan)
        db.session.commit()

    # Reservation 관련
    def save_reservation(self, reservation: ReservationModel) -> ReservationModel:
        db.session.add(reservation)
        db.session.commit()
        return reservation

    def find_reservations_by_user(self, user_id: int) -> List[ReservationModel]:
        return ReservationModel.query.filter_by(user_id=user_id).all()

    def delete_reservation(self, reservation_id: int):
        res = db.session.get(ReservationModel, reservation_id)
        if res:
            db.session.delete(res)
            db.session.commit()
    
    def find_conflicting_reservation(self, caravan_id: int, start_date: date, end_date: date) -> Optional[ReservationModel]:
        return ReservationModel.query.filter(
            and_(
                ReservationModel.caravan_id == caravan_id,
                ReservationModel.status != 'cancelled',
                ReservationModel.end_date > start_date,
                ReservationModel.start_date < end_date
            )
        ).first()

    # Inquiry 관련
    def save_inquiry(self, inquiry: InquiryModel) -> InquiryModel:
        db.session.add(inquiry)
        db.session.commit()
        return inquiry

    def find_inquiries_by_user(self, user_id: int) -> List[InquiryModel]:
        return InquiryModel.query.filter_by(user_id=user_id).all()

    def find_all_inquiries(self) -> List[InquiryModel]:
        return InquiryModel.query.all()

    def find_inquiry_by_id(self, inquiry_id: int) -> Optional[InquiryModel]:
        return db.session.get(InquiryModel, inquiry_id)