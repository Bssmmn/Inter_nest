const form = document.getElementById('form');
const message = document.getElementById('message');
const button = form.querySelector('button');
const nextPage = location.search === '?add-room' ? '/rooms/new' : '/';

document.getElementById('other').href += location.search;

if (location.pathname === '/verify' && sessionStorage.getItem('email')) {
  document.getElementById('email').textContent = sessionStorage.getItem('email');
}

form.addEventListener('submit', async function (event) {
  event.preventDefault();
  button.disabled = true;
  message.textContent = 'Please wait...';

  const response = await fetch(location.pathname, {
    method: 'POST',
    headers: {'Content-Type': 'application/json'},
    body: JSON.stringify(Object.fromEntries(new FormData(form)))
  }).finally(function () {
    button.disabled = false;
    message.textContent = '';
  });
  if (response.ok) {
    if (location.pathname === '/signup') {
      sessionStorage.setItem('email', form.elements.email.value);
    }
        location.href = location.pathname === '/signup' ? '/verify' + location.search : nextPage;
    return;
  }

  const answer = await response.json();
  message.textContent = typeof answer.detail === 'string' ? answer.detail : 'Please check your answers.';
});
