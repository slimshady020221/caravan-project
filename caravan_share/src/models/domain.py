from dataclasses import dataclass, field
from typing import Optional, List
from datetime import date
from decimal import Decimal

@dataclass
class User:
    id: Optional[int]
    name: str
    email: str
    password: str
    balance: Decimal
    is_host: bool = False # 호스트 구분 필드

@dataclass
class Caravan:
    id: Optional[int]
    host_id: int
    name: str
    location: str
    price_per_day: Decimal
    max_people: int
    status: str = 'available' # 사용가능, 예약됨, 정비중

@dataclass
class Reservation:
    id: Optional[int]
    user_id: int
    caravan_id: int
    start_date: date
    end_date: date
    total_price: Decimal
    status: str = 'pending'

@dataclass
class Inquiry:
    id: Optional[int]
    user_id: int
    title: str
    content: str
    status: str = 'pending' # pending, replied, closed
    created_at: date = field(default_factory=date.today)
    reply_content: Optional[str] = None