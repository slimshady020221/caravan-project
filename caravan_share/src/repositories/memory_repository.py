from typing import List, Optional, Dict
from datetime import date
from decimal import Decimal

from models.domain import User, Caravan, Reservation, Inquiry 
from exceptions.custom_exceptions import NotFoundError

class InMemoryRepository:
    def __init__(self):
        self.users: Dict[int, User] = {}
        self.caravans: Dict[int, Caravan] = {}
        self.reservations: Dict[int, Reservation] = {}
        self.inquiries: Dict[int, Inquiry] = {} 
        
        # [수정됨] 테스트용 유저 (ID=1)에게 is_host=True 권한 부여
        self.users[1] = User(id=1, name="관리자", email="test@test.com", password="pw", balance=Decimal(1000000), is_host=True)

    def find_user_by_id(self, user_id: int) -> Optional[User]:
        return self.users.get(user_id)

    def find_user_by_email(self, email: str) -> Optional[User]:
        for user in self.users.values():
            if user.email == email:
                return user
        return None

    def save_user(self, user: User) -> User:
        if user.id is None:
            user.id = len(self.users) + 1
        self.users[user.id] = user
        return user
    
    def find_caravan_by_id(self, caravan_id: int) -> Optional[Caravan]:
        return self.caravans.get(caravan_id)

    def find_all_caravans(self) -> List[Caravan]:
        return list(self.caravans.values())

    def save_caravan(self, caravan: Caravan):
        self.caravans[caravan.id] = caravan

    def save_reservation(self, reservation: Reservation) -> Reservation:
        reservation.id = len(self.reservations) + 1
        self.reservations[reservation.id] = reservation
        return reservation

    # 문의 내역 저장
    def save_inquiry(self, inquiry: Inquiry) -> Inquiry:
        if inquiry.id is None:
            inquiry.id = len(self.inquiries) + 1
        self.inquiries[inquiry.id] = inquiry
        return inquiry

    # 유저 ID로 문의 내역 조회
    def find_inquiries_by_user(self, user_id: int) -> List[Inquiry]:
        return [i for i in self.inquiries.values() if i.user_id == user_id]
    
    # 모든 문의 내역 조회 (Host용)
    def find_all_inquiries(self) -> List[Inquiry]:
        return list(self.inquiries.values())

    def find_inquiry_by_id(self, inquiry_id: int) -> Optional[Inquiry]:
        return self.inquiries.get(inquiry_id)

    def find_conflicting_reservation(self, caravan_id: int, start_date: date, end_date: date) -> Optional[Reservation]:
        for res in self.reservations.values():
            if res.caravan_id == caravan_id and res.status != 'cancelled':
                if (start_date < res.end_date and end_date > res.start_date):
                    return res
        return None