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
