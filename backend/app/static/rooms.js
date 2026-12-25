const form = document.getElementById('form');
const message = document.getElementById('message');
const rooms = document.getElementById('rooms');

function addText(card, tag, text) {
  const element = document.createElement(tag);
  element.textContent = text;
  card.append(element);
  return element;
}

function makeCard(room) {
  const card = document.createElement('article');
  card.className = 'room';
  card.style.animationDelay = rooms.children.length * 0.1 + 's';

  const badge = addText(card, 'span', room.room_type);
  badge.className = 'badge ' + room.room_type.split(' ')[0].toLowerCase();
  addText(card, 'h3', room.title);
  addText(card, 'strong', room.rent.toLocaleString('en') + ' ₸ a month');
  addText(card, 'p', room.city + ', ' + room.district);
  addText(card, 'p', room.description);

  const facts = document.createElement('ul');
  addText(facts, 'li', 'Free from ' + room.available_from);
  addText(facts, 'li', 'Free places: ' + room.places);
  addText(facts, 'li', 'Shortest stay in months: ' + room.min_stay_months);
  addText(facts, 'li', 'Deposit: ' + room.deposit.toLocaleString('en') + ' ₸');
  addText(facts, 'li', room.utilities_included ? 'Water, heating and electricity included' : 'Water, heating and electricity cost extra');
  card.append(facts);
  return card;
}

async function search() {
  const filters = new URLSearchParams();
  for (const [name, value] of new FormData(form)) {
    if (value) filters.set(name, value);
  }

  const response = await fetch('/listings?' + filters);
  rooms.innerHTML = '';
  if (!response.ok) {
    message.textContent = 'Something went wrong. Please check your search.';
    return;
  }

  const found = await response.json();
  message.textContent = found.length ? 'Rooms for you: ' + found.length : 'No rooms yet. Try a higher price or all districts.';
  for (const room of found) {
    rooms.append(makeCard(room));
  }
}

async function start() {
  const address = new URLSearchParams(location.search);
  if (address.has('city')) {
    form.elements.gender.value = address.get('gender');
    form.elements.city.value = address.get('city');
  }
  await loadDistricts();
  await search();
}

form.addEventListener('submit', function (event) {
  event.preventDefault();
  search();
});

start();
