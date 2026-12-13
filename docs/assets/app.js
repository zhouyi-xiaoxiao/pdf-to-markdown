document.addEventListener('DOMContentLoaded', () => {
  const matrixSearch = document.getElementById('matrix-search');
  const parserFilter = document.getElementById('parser-filter');
  const matrixBody = document.getElementById('matrix-body');
  const datasetSearch = document.getElementById('dataset-search');
  const datasetGrid = document.getElementById('dataset-grid');

  const applyMatrixFilters = () => {
    if (!matrixBody) return;
    const query = (matrixSearch?.value || '').trim().toLowerCase();
    const parser = parserFilter?.value || 'all';
    matrixBody.querySelectorAll('tr').forEach((row) => {
      const matchesText = !query || (row.dataset.docSearch || '').includes(query);
      row.classList.toggle('is-hidden', !matchesText);
    });
    matrixBody.closest('table')?.querySelectorAll('[data-parser]').forEach((cell) => {
      cell.classList.toggle('is-hidden', parser !== 'all' && cell.dataset.parser !== parser);
    });
  };

  matrixSearch?.addEventListener('input', applyMatrixFilters);
  parserFilter?.addEventListener('change', applyMatrixFilters);

  datasetSearch?.addEventListener('input', () => {
    const query = datasetSearch.value.trim().toLowerCase();
    datasetGrid?.querySelectorAll('[data-dataset-search]').forEach((card) => {
      card.classList.toggle('is-hidden', Boolean(query) && !card.dataset.datasetSearch.includes(query));
    });
  });
});
