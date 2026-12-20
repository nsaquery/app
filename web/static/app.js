// IDR Query — lightweight client-side JS for the public website.
// Interacts with the Flask API endpoints at http://localhost:5000/api/...

const API_BASE = 'http://localhost:5000';

async function apiCall(path, params = {}) {
  const res = await fetch(`${API_BASE}${path}?${JSON.stringify(params)}`);
  if (!res.ok) throw new Error(`HTTP ${res.status}: ${res.statusText}`);
  return res.json();
}

async function search(query, type = 'provider', match = 'exact', limit = 50) {
  const q = query.trim().toLowerCase();
  const t = type;
  const m = match;

  // Build query string
  const qs = new URLSearchParams({
    q,
    type,
    match,
    limit: limit.toString(),
  });

  const results = await apiCall('/api/search', qs);
  return results.results.map(r => ({ value: r.value, type: r.type, source: r.source }));
}

async function getStats() {
  return await apiCall('/api/statistics');
}

async function exportCSV(format = 'csv') {
  const params = {};
  if (format === 'csv') params.format = format;
  const result = await apiCall('/api/export?format=' + format, params);
  return result.contentType; // placeholder; actual CSV is returned via response
}

document.addEventListener('DOMContentLoaded', async () => {
  console.log('IDR Query website ready');

  // Search form
  document.querySelectorAll('form').forEach(form => {
    form.addEventListener('submit', async e => {
      e.preventDefault();
      const q = document.getElementById('q').value.trim();
      const type = document.getElementById('type').value;
      const match = document.getElementById('match').value;
      const period = document.getElementById('period').value || '2023 Q1';
      const limit = parseInt(document.getElementById('limit').value) || 50;

      try {
        const results = await search(q, type, match, limit);
        document.querySelector('.results-list').innerHTML = '';
        results.forEach(r => {
          const li = document.createElement('li');
          li.innerHTML = `<span class="result-value">${r.value}</span><span class="result-type">${r.type}</span><span class="result-source">${r.source.replace(/v_/g,' ').replace('_',' ')}</span>`;
          document.querySelector('.results-list').appendChild(li);
        });
      } catch (e) {
        document.querySelector('.results-list').innerHTML = '<p style="color:#666">Error searching: ' + e.message + '</p>';
      }
    });
  });

  // Stats button
  document.getElementById('statsBtn').addEventListener('click', async () => {
    const stats = await getStats();
    alert(JSON.stringify(stats, null, 2));
  });

  // Export button
  document.querySelectorAll('button[type=submit]').forEach(btn => {
    btn.addEventListener('click', async () => {
      const f = document.getElementById('exportForm').querySelector('input[name="format"]').value || 'csv';
      const params = {};
      if (f !== 'csv') params.format = f;
      const result = await exportCSV(f, params);
      downloadFile(result);
    });
  });
});

function downloadFile(content, filename) {
  const blob = new Blob([content], { type: content.mimetype || 'text/plain' });
  const url = `data:application/octet-stream;filename=${encodeURIComponent(filename)}`;
  const a = document.createElement('a');
  a.href = url;
  a.download = filename;
  a.click();
}
