from datetime import date

from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from sqlalchemy import select

from app.database import SessionLocal
from app.auth import router as auth_router
from app.matching import score_parts
from app.models import RoommatePreferences, StudentProfile
from app.rooms import router

app = FastAPI(title='InterNest API')
app.mount('/static', StaticFiles(directory='app/static'), name='static')
app.include_router(router)
app.include_router(auth_router)

class Answers(BaseModel):
    gender: str = 'woman'
    city: str = 'Almaty'
    budget_min: int = 80000
    budget_max: int = 160000
    move_in_from: date = date(2027, 1, 10)
    move_in_to: date = date(2027, 2, 28)
    stay_months_min: int = 3
    stay_months_max: int = 10
    smokes: bool = False
    accepts_smoking: bool = False
    has_pets: bool = False
    accepts_pets: bool = True
    cleanliness: int = Field(5, ge=1, le=5)
    bedtime_hour: int = 23
    weekend: str = 'Likes to stay in on weekends'
    music: str = 'Jazz'
    hobbies: list[str] = ['Shopping', 'Swimming']


def can_live_together(me, other):
    if me.budget_min > other.budget_max or other.budget_min > me.budget_max:
        return False
    if me.move_in_from > other.move_in_to or other.move_in_from > me.move_in_to:
        return False
    if me.stay_months_min > other.stay_months_max or other.stay_months_min > me.stay_months_max:
        return False
    if me.smokes and not other.accepts_smoking:
        return False
    if other.smokes and not me.accepts_smoking:
        return False
    if me.has_pets and not other.accepts_pets:
        return False
    if other.has_pets and not me.accepts_pets:
        return False
    return True




def match_words(points):
    if points >= 0.5:
        return 'Great match'
    if points >= 0:
        return 'Good match'
    if points >= -0.5:
        return 'Some differences'
    return 'Not a great fit'


@app.get('/')
def home():
    return FileResponse('app/static/index.html')


@app.get('/find')
def find():
    return FileResponse('app/static/find.html')


@app.get('/results')
def results_page():
    return FileResponse('app/static/results.html')


@app.get('/health')
def health():
    return {'status': 'ok'}


@app.post('/matches')
def matches(me: Answers):
    with SessionLocal() as db:
        results = []
        for student in db.scalars(select(StudentProfile)).all():
            if not student.seeking_roommates:
                continue
            if student.gender != me.gender:
                continue
            if student.city != me.city:
                continue
            other = db.get(RoommatePreferences, student.account_id)
            if not can_live_together(me, other):
                continue
            parts = score_parts(vars(me), vars(other))
            points = sum(parts.values())
            results.append({
                'name': student.display_name,
                'university': student.university,
                'score': round(points, 2),
                'words': match_words(points),
                'parts': parts,
                'cleanliness': other.cleanliness,
                'bedtime_hour': other.bedtime_hour,
                'weekend': other.weekend,
                'music': other.music,
                'main_hobby': other.main_hobby,
            })
        results.sort(key=lambda person: person['score'], reverse=True)
        return results[:5]