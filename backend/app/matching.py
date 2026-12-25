"""Score roommates with the saved logistic regression model."""
import json
from pathlib import Path

MODEL = json.loads(Path(__file__).with_name('roommate_model.json').read_text())
WEIGHTS = MODEL['weights']
BEDTIME_NAMES = {21: '9 pm', 23: '11 pm', 25: '1 am'}


def score_parts(student, candidate):
    """Return what each habit adds to, or takes from, the candidate's score.

    Both people are dictionaries with: cleanliness, bedtime_hour, main_hobby,
    hobbies, music and weekend. Hours after midnight continue from 24 (1 am = 25).
    An answer that the model never saw in training adds 0.
    """
    parts = {
        'cleanliness': WEIGHTS.get('cleanliness=' + candidate['cleanliness'], 0),
        'bedtime': WEIGHTS.get('bedtime=' + BEDTIME_NAMES.get(candidate['bedtime_hour'], ''), 0),
        'hobby': WEIGHTS.get('hobby=' + candidate['main_hobby'], 0),
        'music': WEIGHTS.get('music=' + candidate['music'], 0),
        'weekend': WEIGHTS.get('social=' + candidate['weekend'], 0),
        'shared_hobby': 0,
        'same_music': 0,
        'same_weekend': 0,
    }
    if candidate['main_hobby'] in student['hobbies']:
        parts['shared_hobby'] = WEIGHTS['shared_hobby']
    if candidate['music'] == student['music'] and candidate['music'] != 'Other':
        parts['same_music'] = WEIGHTS['same_music']
    if candidate['weekend'] == student['weekend']:
        parts['same_weekend'] = WEIGHTS['same_weekend']

    hours_apart = abs(candidate['bedtime_hour'] - student['bedtime_hour'])
    parts['bedtime_closeness'] = -hours_apart / MODEL['bedtime_scale'] * WEIGHTS['bedtime_closeness']
    return parts


def score(student, candidate):
    """A higher score means a better match. It is not a percentage."""
    return sum(score_parts(student, candidate).values())
