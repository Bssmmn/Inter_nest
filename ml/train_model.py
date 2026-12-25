"""Train the main model from the final notebook and save its weights.

Run from the nesti folder:  python ml/train_model.py
The app only needs the saved JSON file, so it does not need scikit-learn.
"""
import json
from hashlib import sha256
from pathlib import Path
from urllib.request import urlretrieve

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import GroupShuffleSplit

ROOT = Path(__file__).resolve().parent.parent
DATA_FILE = ROOT / 'ml' / 'data' / 'shafranek_2021_roommate_choice.csv'
MODEL_FILE = ROOT / 'backend' / 'app' / 'roommate_model.json'
DATA_URL = ('https://redivis.com/api/v1/tables/datapages.irw_conjoint:v5_0.'
            'shafranek_2021_roommate_choice/rows?format=csv')
DATA_HASH = '79ea9d09082bbb6c1b247ea8e535ce03e376da922ad79f36ab11651ba981bb27'

FIELDS = ['cleanliness', 'bedtime', 'hobby', 'music', 'social']
CANDIDATE_HOURS = {'9 pm': 21, '11 pm': 23, '1 am': 25}
STUDENT_HOURS = {'9:00 PM': 21, '10:00 PM': 22, '11:00 PM': 23,
                 'Midnight': 24, '1:00 AM': 25, '2 am or later': 26}
WEEKEND = {'Likes to stay in on weekends': 'I like to stay in on weekends.',
           'Likes to go to parties on weekends': 'I like to go to parties on weekends.'}


def load_pairs():
    """Return profile A, profile B and the answer (1 = the student picked A)."""
    if not DATA_FILE.exists():
        DATA_FILE.parent.mkdir(parents=True, exist_ok=True)
        urlretrieve(DATA_URL, DATA_FILE)
    assert sha256(DATA_FILE.read_bytes()).hexdigest() == DATA_HASH

    data = pd.read_csv(DATA_FILE)
    a = data[data['profile'] == 1].set_index(['id', 'task']).sort_index()
    b = data[data['profile'] == 2].set_index(['id', 'task']).sort_index()
    valid = (a['choice'] + b['choice']) == 1
    return a[valid], b[valid], a.loc[valid, 'choice'].astype(int)


def habits_in_common(profile):
    """Compare a candidate with the student who is choosing."""
    hobby = [np.nan if pd.isna(own) or pd.isna(shown) else float(shown in own.split(','))
             for shown, own in zip(profile['attr_hobby'], profile['cov_own_hobbies'])]
    music = (profile['attr_music'] == profile['cov_own_music']).astype(float)
    music = music.where(profile['attr_music'].notna() & profile['cov_own_music'].notna())
    shown_weekend = profile['attr_social'].map(WEEKEND)
    weekend = (shown_weekend == profile['cov_own_social']).astype(float)
    weekend = weekend.where(shown_weekend.notna() & profile['cov_own_social'].notna())
    hours_apart = (profile['attr_bedtime'].map(CANDIDATE_HOURS)
                   - profile['cov_own_bedtime'].map(STUDENT_HOURS)).abs()
    return pd.DataFrame({'shared_hobby': hobby, 'same_music': music,
                         'same_weekend': weekend, 'bedtime_closeness': -hours_apart},
                        index=profile.index)


def agreement(answer, chance_a):
    """Share of correct choices. A 50/50 tie counts as half, like the notebook."""
    right = (chance_a > 0.5) == answer.to_numpy()
    return round(float(np.where(np.isclose(chance_a, 0.5), 0.5, right).mean()), 4)


def main():
    a, b, answer = load_pairs()
    students = answer.index.get_level_values('id')

    # Same split as the notebook: 142 / 30 / 31 students.
    split = GroupShuffleSplit(n_splits=1, test_size=0.30, random_state=42)
    train, rest = next(split.split(answer, groups=students))
    split = GroupShuffleSplit(n_splits=1, test_size=0.50, random_state=42)
    validation, test = next(split.split(rest, groups=students[rest]))
    validation, test = rest[validation], rest[test]

    # Every input is "candidate A minus candidate B".
    columns = {}
    for field in FIELDS:
        shown_a, shown_b = a['attr_' + field], b['attr_' + field]
        for value in sorted(set(shown_a.iloc[train].dropna()) | set(shown_b.iloc[train].dropna())):
            columns[field + '=' + value] = (shown_a == value).astype(float) - (shown_b == value)
    x = pd.concat([pd.DataFrame(columns),
                   (habits_in_common(a) - habits_in_common(b)).fillna(0)], axis=1)

    # Bedtime is in hours, so put it on a similar scale to the other inputs.
    bedtime_scale = x['bedtime_closeness'].iloc[train].std(ddof=0)
    x['bedtime_closeness'] = x['bedtime_closeness'] / bedtime_scale

    model = LogisticRegression(fit_intercept=False, C=1, max_iter=1000)
    model.fit(x.iloc[train], answer.iloc[train])

    scores = {name: agreement(answer.iloc[rows], model.predict_proba(x.iloc[rows])[:, 1])
              for name, rows in [('train', train), ('validation', validation), ('test', test)]}
    print('Agreement:', scores)

    saved = {
        'version': 'logistic-regression-1',
        'trained_on': 'Shafranek (2021) survey of US college students, not InterNest users',
        'agreement': scores,
        'bedtime_scale': float(bedtime_scale),
        'weights': dict(zip(x.columns, model.coef_[0].tolist())),
    }
    MODEL_FILE.write_text(json.dumps(saved, indent=2) + '\n')
    print('Saved', MODEL_FILE.relative_to(ROOT))


if __name__ == '__main__':
    main()
