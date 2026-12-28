const theme = document.getElementById('theme');

function setTheme(dark) {
  document.body.classList.toggle('dark', dark);
  theme.textContent = dark ? 'Light mode' : 'Dark mode';
  localStorage.setItem('dark', dark);
}

setTheme(localStorage.getItem('dark') === 'true');

theme.addEventListener('click', function () {
  setTheme(!document.body.classList.contains('dark'));
});

async function showAccount() {
  const response = await fetch('/me');
  const me = await response.json();
  if (!me) {
    const login = document.createElement('a');
    login.href = '/login';
    login.textContent = 'Log in';
    theme.before(login);
    return;
  }

  const hello = document.createElement('span');
  hello.className = 'hello';
  hello.textContent = 'Hi, ' + me.name;
  const logout = document.createElement('button');
  logout.className = 'quiet';
  logout.type = 'button';
  logout.textContent = 'Log out';
  logout.addEventListener('click', async function () {
    await fetch('/logout', {method: 'POST'});
    location.href = '/';
  });
  theme.before(hello, logout);
}

showAccount();
