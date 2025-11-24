from datetime import date
from decimal import Decimal

# 점(..) 제거하고 절대 경로로 변경
from models.domain import Reservation
from exceptions.custom_exceptions import NotFoundError, DateConflictError, InsufficientBalanceError

class BookingService:
    def __init__(self, repository):
        self.repo = repository

    def create_reservation(self, user_id: int, caravan_id: int, start_date: date, end_date: date) -> Reservation:
        # 1. 유저 확인
        user = self.repo.find_user_by_id(user_id)
        if not user:
            raise NotFoundError(f"User {user_id} not found")

        # 2. 카라반 확인
        caravan = self.repo.find_caravan_by_id(caravan_id)
        if not caravan:
            raise NotFoundError(f"Caravan {caravan_id} not found")

        # 3. 날짜 검증
        if start_date >= end_date:
            raise ValueError("종료일은 시작일보다 뒤여야 합니다.")

        conflict = self.repo.find_conflicting_reservation(caravan_id, start_date, end_date)
        if conflict:
            raise DateConflictError(f"해당 날짜에 이미 예약이 있습니다.")

        # 4. 가격 계산 및 잔액 확인
        days = (end_date - start_date).days
        total_price = caravan.price_per_day * Decimal(days)

        if user.balance < total_price:
            raise InsufficientBalanceError(f"잔액 부족. 필요: {total_price}, 보유: {user.balance}")

        # 5. 결제 및 예약 생성 (트랜잭션)
        user.balance -= total_price
        
        reservation = Reservation(
            id=None, # DB 저장 시 생성
            user_id=user_id,
            caravan_id=caravan_id,
            start_date=start_date,
            end_date=end_date,
            total_price=total_price,
            status="confirmed"
        )
        
        return self.repo.save_reservation(reservation)