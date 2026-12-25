from sqlalchemy import select

from app.database import SessionLocal
from app.models import RoommatePreferences

# Middle asking rent in Almaty, June 2026 (Krisha.kz, quoted by mytrade.kz)
RENT = {1: 200000, 2: 300000, 3: 400000}

with SessionLocal() as db:
    answers = db.scalars(select(RoommatePreferences)).all()
    for rooms, rent in RENT.items():
        share = rent / rooms
        can_pay = 0
        for person in answers:
            if person.budget_max >= share:
                can_pay = can_pay + 1
        print(rooms, 'rooms:', round(share), 'KZT each,', can_pay, 'of', len(answers), 'can pay')