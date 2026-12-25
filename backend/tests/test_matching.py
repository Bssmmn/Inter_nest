from app.matching import score

ME = {'cleanliness': 'Very clean and tidy', 'bedtime_hour': 23, 'main_hobby': 'Shopping',
      'hobbies': ['Shopping', 'Reading'], 'music': 'Jazz', 'weekend': 'Likes to stay in on weekends'}


def test_cleaner_candidate_scores_higher():
    messy = {**ME, 'cleanliness': 'Not at all clean and tidy'}
    assert score(ME, ME) > score(ME, messy)


def test_similar_candidate_scores_higher():
    different = {**ME, 'bedtime_hour': 26, 'weekend': 'Likes to go to parties on weekends'}
    assert score(ME, ME) > score(ME, different)


def test_unknown_answer_does_not_crash():
    unknown = {**ME, 'music': 'Pop', 'main_hobby': 'Reading', 'bedtime_hour': 24}
    assert isinstance(score(ME, unknown), float)
