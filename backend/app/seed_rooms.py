"""Add made-up rooms, so the search has something to show."""
from datetime import date

from sqlalchemy import delete

from app.database import SessionLocal
from app.models import Listing

# title, gender, city, district, room type, rent, places, free from
ROOMS = [
    ('Sunny room near the park', 'woman', 'Almaty', 'Bostandyk', 'Private room', 150000, 1, date(2027, 1, 10)),
    ('Bed in a quiet shared room', 'woman', 'Almaty', 'Almaly', 'Shared room', 90000, 2, date(2027, 1, 5)),
    ('Two-room flat for friends', 'woman', 'Almaty', 'Auezov', 'Whole flat', 300000, 2, date(2027, 2, 1)),
    ('Room with a big desk', 'woman', 'Astana', 'Yesil', 'Private room', 140000, 1, date(2027, 1, 15)),
    ('Room close to the metro', 'man', 'Almaty', 'Almaly', 'Private room', 145000, 1, date(2027, 1, 12)),
    ('Shared room for students', 'man', 'Almaty', 'Auezov', 'Shared room', 80000, 3, date(2027, 1, 8)),
    ('Small flat with a balcony', 'man', 'Astana', 'Saryarka', 'Whole flat', 220000, 2, date(2027, 2, 10)),
    ('Calm room, tidy flat', 'man', 'Astana', 'Nura', 'Private room', 130000, 1, date(2027, 1, 20)),
]

with SessionLocal() as db:
    db.execute(delete(Listing).where(Listing.is_demo))
    for title, gender, city, district, room_type, rent, places, free_from in ROOMS:
        db.add(Listing(
            title=title, description='Made-up room for the prototype.', gender=gender,
            city=city, district=district, room_type=room_type, rent=rent, deposit=rent // 2,
            utilities_included=False, places=places, available_from=free_from,
            min_stay_months=3, is_demo=True))
    db.commit()
print(len(ROOMS), 'rooms added')
