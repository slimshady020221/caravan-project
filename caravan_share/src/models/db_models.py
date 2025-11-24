from datetime import datetime, date
from decimal import Decimal
from flask_sqlalchemy import SQLAlchemy
from dataclasses import dataclass, field

db = SQLAlchemy()

# --------------------
# SQLAlchemy ORM Models
# --------------------

class UserModel(db.Model):
    __tablename__ = 'users'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(80), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password = db.Column(db.String(256), nullable=False)
    balance = db.Column(db.Numeric(10, 2), default=Decimal('1000000.00'))
    is_host = db.Column(db.Boolean, default=False)
    
    reservations = db.relationship('ReservationModel', backref='user', lazy=True)
    inquiries = db.relationship('InquiryModel', backref='user', lazy=True)

class CaravanModel(db.Model):
    __tablename__ = 'caravans'
    id = db.Column(db.Integer, primary_key=True)
    host_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    name = db.Column(db.String(100), nullable=False)
    location = db.Column(db.String(100), nullable=False)
    price_per_day = db.Column(db.Numeric(10, 2), nullable=False)
    max_people = db.Column(db.Integer, nullable=False)
    status = db.Column(db.String(20), default='available')
    image_filename = db.Column(db.String(150), nullable=True) 
    
    reservations = db.relationship('ReservationModel', backref='caravan', lazy=True)

class ReservationModel(db.Model):
    __tablename__ = 'reservations'
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    caravan_id = db.Column(db.Integer, db.ForeignKey('caravans.id'), nullable=False)
    start_date = db.Column(db.Date, nullable=False)
    end_date = db.Column(db.Date, nullable=False)
    total_price = db.Column(db.Numeric(10, 2), nullable=False)
    status = db.Column(db.String(20), default='confirmed')

class InquiryModel(db.Model):
    __tablename__ = 'inquiries'
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    title = db.Column(db.String(100), nullable=False)
    content = db.Column(db.Text, nullable=False)
    status = db.Column(db.String(20), default='pending')
    created_at = db.Column(db.Date, default=datetime.utcnow().date())
    reply_content = db.Column(db.Text, nullable=True)