"""Find roommates: first the rules remove people, then the model ranks the rest."""
from datetime import date
from typing import Literal

from pydantic import BaseModel, Field, model_validator
from sqlalchemy import select

from app.matching import score_parts
from app.models import Account, RoommatePreferences, StudentProfile
from app.options import BEDTIMES, CITIES, HOBBIES, MUSIC, WEEKENDS

HABITS = ['cleanliness', 'bedtime_hour', 'main_hobby', 'hobbies', 'music', 'weekend']


class Answers(BaseModel):
    """What the student fills in on the page. It is used once and not saved."""
    city: Literal[tuple(CITIES)]
    budget_min: int = Field(ge=0, le=10_000_000)
    budget_max: int = Field(ge=0, le=10_000_000)
    move_in_from: date
    move_in_to: date
    stay_months_min: int = Field(ge=1, le=60)
    stay_months_max: int = Field(ge=1, le=60)
    smokes: bool
    accepts_smoking: bool
    has_pets: bool
    accepts_pets: bool
    bedtime_hour: int = Field(ge=21, le=26)
    weekend: Literal[tuple(WEEKENDS)]
    music: Literal[tuple(MUSIC)]
    hobbies: list[Literal[tuple(HOBBIES)]] = Field(min_length=1)

    @model_validator(mode='after')
    def check_ranges(self):
        if self.budget_min > self.budget_max:
            raise ValueError('The lowest budget is above the highest budget.')
        if self.move_in_from > self.move_in_to:
            raise ValueError('The first move-in date is after the last one.')
        if self.stay_months_min > self.stay_months_max:
            raise ValueError('The shortest stay is longer than the longest stay.')
        return self


def problem(student, candidate):
    """Return the first rule that two people break, or None if they fit."""
    if student.budget_min > candidate.budget_max or candidate.budget_min > student.budget_max:
        return 'budget'
    if student.move_in_from > candidate.move_in_to or candidate.move_in_from > student.move_in_to:
        return 'move-in dates'
    if (student.stay_months_min > candidate.stay_months_max
            or candidate.stay_months_min > student.stay_months_max):
        return 'length of stay'
    if (student.smokes and not candidate.accepts_smoking) or (candidate.smokes and not student.accepts_smoking):
        return 'smoking'
    if (student.has_pets and not candidate.accepts_pets) or (candidate.has_pets and not student.accepts_pets):
        return 'pets'
    return None


def reasons(student, candidate):
    """Say in simple words what fits well."""
    found = []
    hours_apart = abs(student.bedtime_hour - candidate.bedtime_hour)
    if hours_apart == 0:
        found.append('Same bedtime')
    elif hours_apart == 1:
        found.append('Bedtime only 1 hour apart')
    if student.weekend == candidate.weekend:
        found.append('Same kind of weekend')
    if student.music == candidate.music and candidate.music != 'Other':
        found.append('Same music: ' + candidate.music)
    if candidate.main_hobby in student.hobbies:
        found.append('Shared hobby: ' + candidate.main_hobby)
    if candidate.cleanliness != 'Not at all clean and tidy':
        found.append(candidate.cleanliness)
    return found


def recommend(db, answers, how_many=5):
    people = db.execute(
        select(StudentProfile, RoommatePreferences)
        .join(Account, Account.id == StudentProfile.account_id)
        .join(RoommatePreferences, RoommatePreferences.profile_id == StudentProfile.account_id)
        .where(Account.status == 'active', StudentProfile.seeking_roommates,
               StudentProfile.city == answers.city)
    ).all()

    student = answers.model_dump()
    removed = {}
    matches = []
    for profile, candidate in people:
        broken_rule = problem(answers, candidate)
        if broken_rule:
            removed[broken_rule] = removed.get(broken_rule, 0) + 1
            continue
        parts = score_parts(student, {habit: getattr(candidate, habit) for habit in HABITS})
        matches.append({
            'name': profile.display_name,
            'university': profile.university,
            'is_demo': profile.is_demo,
            'budget': [candidate.budget_min, candidate.budget_max],
            'move_in': [candidate.move_in_from, candidate.move_in_to],
            'bedtime': BEDTIMES[candidate.bedtime_hour],
            'weekend': candidate.weekend,
            'music': candidate.music,
            'main_hobby': candidate.main_hobby,
            'cleanliness': candidate.cleanliness,
            'reasons': reasons(answers, candidate),
            'score': round(sum(parts.values()), 3),
            'score_parts': {name: round(value, 3) for name, value in parts.items()},
        })

    matches.sort(key=lambda match: (-match['score'], match['name']))
    return {'checked': len(people), 'removed': removed, 'fit': len(matches), 'matches': matches[:how_many]}
