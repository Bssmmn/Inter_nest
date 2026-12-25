const answers = JSON.parse(sessionStorage.getItem('answers'));
const title = document.getElementById('title');
const message = document.getElementById('message');
const people = document.getElementById('people');
const colours = {
  'Great match': 'great',
  'Good match': 'good',
  'Some differences': 'some',
  'Not a great fit': 'low'
};

function compare(person) {
  const good = [];
  const different = [];

  const quiet = person.weekend === 'Likes to stay in on weekends';
  if (person.weekend === answers.weekend) {
    good.push(quiet ? 'You both like quiet weekends' : 'You both like to go to parties');
  } else {
    different.push(quiet ? 'Likes quiet weekends' : 'Likes to go to parties on weekends');
  }

  const hours = person.bedtime_hour - answers.bedtime_hour;
  if (hours === 0) {
    good.push('You go to bed at the same time');
  } else {
    const when = hours < 0 ? 'earlier' : 'later';
    different.push('Goes to bed about ' + Math.abs(hours) + ' h ' + when + ' than you');
  }

  if (person.cleanliness === 'Not at all clean and tidy') {
    different.push('Is not very tidy');
  } else {
    good.push(person.cleanliness);
  }

  if (person.music === answers.music && person.music !== 'Other') {
    good.push('You both like the same music: ' + person.music);
  }
  if (answers.hobbies.includes(person.main_hobby)) {
    good.push('You share a hobby: ' + person.main_hobby);
  }
  return {good, different};
}

function fillList(id, sentences) {
  const list = document.getElementById(id);
  list.innerHTML = '';
  for (const sentence of sentences) {
    const line = document.createElement('li');
    line.textContent = sentence;
    list.append(line);
  }
  if (sentences.length === 0) {
    list.textContent = 'Nothing special here.';
  }
}

function showPerson(person, card) {
  for (const other of people.children) {
    other.classList.remove('chosen');
  }
  card.classList.add('chosen');

  document.getElementById('name').textContent = person.name;
  const words = document.getElementById('words');
  words.textContent = person.words;
  words.className = 'badge ' + colours[person.words];
  document.getElementById('university').textContent = person.university;
  const result = compare(person);
  fillList('good', result.good);
  fillList('different', result.different);
  document.getElementById('details').hidden = false;
  document.getElementById('bird').animate({translate: ['0 0', '0 -20px', '0 0']}, 500);
}

async function start() {
  if (!answers) {
    location.href = '/find';
    return;
  }

  const response = await fetch('/matches', {
    method: 'POST',
    headers: {'Content-Type': 'application/json'},
    body: JSON.stringify(answers)
  });
  if (!response.ok) {
    title.textContent = 'Something went wrong';
    message.textContent = 'Please go back and check your answers.';
    return;
  }

  const matches = await response.json();
  if (matches.length === 0) {
    title.textContent = 'No matches yet';
    message.textContent = 'Try a wider budget or other dates.';
    return;
  }

  title.textContent = 'Your matches';
  message.textContent = 'The best match is first. Click a person to see why.';
  for (const person of matches) {
    const card = document.createElement('button');
    card.className = 'card';
    card.style.animationDelay = people.children.length * 0.1 + 's';
    const name = document.createElement('strong');
    name.textContent = person.name;
    const words = document.createElement('span');
    words.textContent = person.words;
    words.className = 'badge ' + colours[person.words];
    card.append(name, words);
    card.addEventListener('click', function () {
      showPerson(person, card);
    });
    people.append(card);
  }
  showPerson(matches[0], people.children[0]);
}

start();
