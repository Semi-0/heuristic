const entries = [...document.querySelectorAll('.study')];
const query = document.querySelector('#query');
const program = document.querySelector('#program');
function filterStudies() {
  const words = query.value.toLowerCase().trim().split(/\s+/);
  let matches = 0;
  for (const entry of entries) {
    const text = entry.textContent.toLowerCase();
    entry.hidden = !entry.id.startsWith(program.value) || !words.every(word => text.includes(word));
    if (!entry.hidden) matches++;
  }
  document.querySelector('#count').textContent = matches + ' of ' + entries.length + ' studies';
}
query.addEventListener('input', filterStudies);
program.addEventListener('change', filterStudies);
document.querySelector('#controls').hidden = false;
filterStudies();
