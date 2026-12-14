const searchBox = document.getElementById('searchBox');
if (searchBox) {
  searchBox.addEventListener('input', () => {
    const term = searchBox.value.toLowerCase().trim();
    const cards = [...document.querySelectorAll('.food-card')];
    let visible = 0;
    cards.forEach(card => {
      const match = card.dataset.search.includes(term);
      card.style.display = match ? '' : 'none';
      if (match) visible++;
    });
    document.getElementById('noResults').classList.toggle('hidden', visible > 0);
  });
}
