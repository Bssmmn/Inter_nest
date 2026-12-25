"""These tests need PostgreSQL. Everything they add is undone at the end."""
from datetime import date

import pytest
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.database import engine
from app.models import Account, RoommatePreferences, StudentProfile

GOOD = dict(
    budget_min=80000, budget_max=150000,
    move_in_from=date(2027, 1, 10), move_in_to=date(2027, 2, 10),
    stay_months_min=3, stay_months_max=10,
    smokes=False, accepts_smoking=False, has_pets=False, accepts_pets=True,
    cleanliness='Very clean and tidy', bedtime_hour=23,
    weekend='Likes to stay in on weekends', music='Jazz',
    main_hobby='Shopping', hobbies=['Shopping', 'Reading'],
)


@pytest.fixture
def db():
    with engine.connect() as connection:
        transaction = connection.begin()
        with Session(connection, join_transaction_mode='create_savepoint') as session:
            yield session
        transaction.rollback()


def add_student(db, **changes):
    account = Account(email='test-student@example.com', password_hash='not-a-real-hash')
    db.add(account)
    db.flush()
    db.add(StudentProfile(account_id=account.id, display_name='Test', university='Test', city='Almaty'))
    db.flush()
    db.add(RoommatePreferences(profile_id=account.id, **{**GOOD, **changes}))
    db.flush()
    return account.id


def test_save_and_read_student(db):
    student_id = add_student(db)
    db.expire_all()
    saved = db.get(RoommatePreferences, student_id)
    assert saved.budget_max == 150000
    assert saved.hobbies == ['Shopping', 'Reading']


@pytest.mark.parametrize('wrong', [
    {'budget_min': 200000},
    {'budget_min': -1},
    {'move_in_from': date(2027, 3, 1)},
    {'stay_months_min': 0},
    {'bedtime_hour': 12},
    {'cleanliness': 'something else'},
    {'main_hobby': 'Swimming'},
])
def test_wrong_answers_are_rejected(db, wrong):
    with pytest.raises(IntegrityError):
        add_student(db, **wrong)


def test_same_email_twice_is_rejected(db):
    add_student(db)
    with pytest.raises(IntegrityError):
        add_student(db)
