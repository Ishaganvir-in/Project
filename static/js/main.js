function filterIdeas(q) {
  const term = (q || '').toLowerCase().trim();
  const tbody = document.getElementById('ideasTable');
  if (!tbody) return;
  [...tbody.querySelectorAll('tr')].forEach(tr => {
    const title = tr.getAttribute('data-title') || '';
    tr.style.display = title.includes(term) ? '' : 'none';
  });
}
