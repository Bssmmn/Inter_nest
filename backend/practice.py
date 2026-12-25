from sqlalchemy import select

from app.database import SessionLocal
from app.matching import score
from app.models import RoommatePreferences, StudentProfile


def get_habits(db, name):
    student = db.scalars(select(StudentProfile).where(StudentProfile.display_name == name)).one()
    answers = db.get(RoommatePreferences, student.account_id)
    return {
        'cleanliness': answers.cleanliness,
        'bedtime_hour': answers.bedtime_hour,
        'main_hobby': answers.main_hobby,
        'hobbies': answers.hobbies,
        'music': answers.music,
        'weekend': answers.weekend,
    }


with SessionLocal() as db:
    sara = get_habits(db, 'Sara')
    results = []

    for student in db.scalars(select(StudentProfile)).all():
        answers = db.get(RoommatePreferences, student.account_id)
        if student.display_name == 'Sara':
            continue
        if student.city != 'Almaty':
            continue
        if answers.smokes:
            continue
        other = get_habits(db, student.display_name)
        results.append((score(sara, other), student.display_name))

    print('Fit the rules:', len(results))
    results.sort(reverse=True)
    for points, name in results[:5]:
        print(name, round(points, 2))