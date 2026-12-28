const form = document.getElementById('form');
const message = document.getElementById('message');

form.addEventListener('submit', async function (event) {
  event.preventDefault();

  const data = new FormData(form);
  const room = Object.fromEntries(data);
  room.utilities_included = data.has('utilities_included');

  const response = await fetch('/listings', {
    method: 'POST',
    headers: {'Content-Type': 'application/json'},
    body: JSON.stringify(room)
  });
  if (response.status === 401) {
    location.href = '/login?add-room';
    return;
  }
  if (!response.ok) {
    message.textContent = 'Your room was not saved. Please check your answers.';
    return;
  }

  location.href = '/rooms?' + new URLSearchParams({gender: room.gender, city: room.city});
});

loadDistricts();
