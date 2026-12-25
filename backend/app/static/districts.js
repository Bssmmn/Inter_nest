const city = document.getElementById('city');
const district = document.getElementById('district');
const firstOption = district.innerHTML;
let districts = {};

function fillDistricts() {
  district.innerHTML = firstOption;
  for (const name of districts[city.value]) {
    district.append(new Option(name));
  }
}

async function loadDistricts() {
  const response = await fetch('/districts');
  districts = await response.json();
  fillDistricts();
  city.addEventListener('change', fillDistricts);
}
