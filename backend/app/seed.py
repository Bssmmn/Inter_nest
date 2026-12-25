"""Fill the database with 40 made-up demo students.

Run from the backend folder:  .venv/bin/python -m app.seed
Running it again replaces the old demo students and touches nobody else.
"""
import random
from datetime import date, timedelta

from sqlalchemy import delete, select

from app.database import SessionLocal
from app.models import Account, RoommatePreferences, StudentProfile
from app.options import CLEANLINESS, HOBBIES, MUSIC, WEEKENDS

NAMES = ['Aigerim', 'Alikhan', 'Amina', 'Arman', 'Asel', 'Bekzat', 'Dana', 'Daniyar', 'Dias', 'Elena',
         'Erlan', 'Farida', 'Ivan', 'Kamila', 'Karina', 'Laura', 'Madina', 'Maksim', 'Malika', 'Marat',
         'Mira', 'Nurlan', 'Olga', 'Omar', 'Polina', 'Rustam', 'Sabina', 'Saltanat', 'Samat', 'Sofia',
         'Tamara', 'Temirlan', 'Timur', 'Togzhan', 'Viktor', 'Yasmin', 'Yerbol', 'Zarina', 'Zhanna', 'Zhibek']


def make_answers(rng, today):
    """Make one set of random answers."""
    budget_min = rng.randrange(60000, 130001, 10000)
    move_in_from = today + timedelta(days=rng.randrange(0, 45))
    stay_months_min = rng.choice([1, 3, 6])
    hobbies = rng.sample(HOBBIES, 3)
    return dict(
        budget_min=budget_min,
        budget_max=budget_min + rng.randrange(30000, 90001, 10000),
        move_in_from=move_in_from,
        move_in_to=move_in_from + timedelta(days=rng.randrange(20, 61)),
        stay_months_min=stay_months_min,
        stay_months_max=stay_months_min + rng.choice([3, 6, 9]),
        smokes=rng.random() < 0.2,
        accepts_smoking=rng.random() < 0.4,
        has_pets=rng.random() < 0.2,
        accepts_pets=rng.random() < 0.6,
        cleanliness=rng.choice(CLEANLINESS),
        bedtime_hour=rng.randrange(21, 27),
        weekend=rng.choice(WEEKENDS),
        music=rng.choice(MUSIC),
        main_hobby=hobbies[0],
        hobbies=hobbies,
    )


def add_demo_students(db, today=None):
    today = today or date.today()
    rng = random.Random(42)  # the same demo students every time

    old = select(StudentProfile.account_id).where(StudentProfile.is_demo)
    db.execute(delete(Account).where(Account.id.in_(old)))

    for number, name in enumerate(NAMES, start=1):
        # '!' is not a real password hash, so nobody can log in as a demo student.
        account = Account(email=f'demo{number:02}@example.com', password_hash='!')
        db.add(account)
        db.flush()
        db.add(StudentProfile(
            account_id=account.id, display_name=name, university='Demo University',
            city='Almaty' if number % 8 else 'Astana', bio='Made-up student for the demo.', is_demo=True))
        db.flush()
        db.add(RoommatePreferences(profile_id=account.id, **make_answers(rng, today)))
    db.flush()
    return len(NAMES)


if __name__ == '__main__':
    with SessionLocal.begin() as session:
        print('Demo students added:', add_demo_students(session))
