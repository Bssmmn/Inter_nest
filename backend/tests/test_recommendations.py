"""These tests need PostgreSQL. Everything they add is undone at the end."""
from datetime import date
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

from app.database import engine
from app.main import app, get_db
from app.models import Account, StudentProfile
from app.recommendations import problem
from app.seed import add_demo_students

ANSWERS = dict(
    city='Almaty', budget_min=80000, budget_max=150000,
    move_in_from='2027-01-10', move_in_to='2027-03-10',
    stay_months_min=3, stay_months_max=10,
    smokes=False, accepts_smoking=True, has_pets=False, accepts_pets=True,
    bedtime_hour=23, weekend='Likes to stay in on weekends', music='Jazz', hobbies=['Shopping'],
)
PERSON = dict(
    budget_min=80000, budget_max=150000, move_in_from=date(2027, 1, 10), move_in_to=date(2027, 3, 10),
    stay_months_min=3, stay_months_max=10,
    smokes=False, accepts_smoking=False, has_pets=False, accepts_pets=False,
)


@pytest.fixture
def db():
    with engine.connect() as connection:
        transaction = connection.begin()
        with Session(connection, join_transaction_mode='create_savepoint') as session:
            add_demo_students(session, today=date(2027, 1, 1))
            yield session
        transaction.rollback()


@pytest.fixture
def client(db):
    app.dependency_overrides[get_db] = lambda: db
    yield TestClient(app)
    app.dependency_overrides.clear()


@pytest.mark.parametrize('change, rule', [
    ({}, None),
    ({'budget_min': 160000, 'budget_max': 200000}, 'budget'),
    ({'move_in_from': date(2027, 5, 1), 'move_in_to': date(2027, 6, 1)}, 'move-in dates'),
    ({'stay_months_min': 11, 'stay_months_max': 12}, 'length of stay'),
    ({'smokes': True}, 'smoking'),
    ({'has_pets': True}, 'pets'),
])
def test_rules_work_in_both_directions(change, rule):
    me = SimpleNamespace(**PERSON)
    other = SimpleNamespace(**{**PERSON, **change})
    assert problem(me, other) == rule
    assert problem(other, me) == rule


def test_best_match_comes_first(client):
    result = client.post('/recommendations', json=ANSWERS).json()
    scores = [match['score'] for match in result['matches']]
    assert len(scores) == 5
    assert scores == sorted(scores, reverse=True)
    assert result['checked'] == result['fit'] + sum(result['removed'].values())


def test_same_answers_give_same_result(client):
    first = client.post('/recommendations', json=ANSWERS).json()
    assert first == client.post('/recommendations', json=ANSWERS).json()


def test_private_data_is_not_sent(client):
    text = client.post('/recommendations', json=ANSWERS).text
    assert 'example.com' not in text
    assert 'password' not in text


def test_inactive_students_are_hidden(client, db):
    db.execute(update(Account).values(status='deactivated'))
    result = client.post('/recommendations', json=ANSWERS).json()
    assert result['checked'] == 0
    assert result['matches'] == []


@pytest.mark.parametrize('wrong', [
    {'budget_min': 200000},
    {'move_in_from': '2027-05-01'},
    {'stay_months_min': 12},
    {'hobbies': []},
    {'music': 'something else'},
    {'city': 'Paris'},
])
def test_wrong_answers_are_rejected(client, wrong):
    assert client.post('/recommendations', json={**ANSWERS, **wrong}).status_code == 422


def test_seeding_twice_does_not_make_copies(db):
    add_demo_students(db, today=date(2027, 1, 1))
    count = db.scalar(select(func.count()).select_from(StudentProfile).where(StudentProfile.is_demo))
    assert count == 40


def test_page_opens(client):
    response = client.get('/')
    assert response.status_code == 200
    assert 'Find roommates' in response.text
