/**
 * Battery Assembly Vision - Reports & Analytics Module
 */

async function loadReports() {
  try {
    const res = await fetch('/api/v1/reports');
    const data = await res.json();
    renderReports(data);
  } catch (e) {
    console.error('Failed to load reports:', e);
  }
}

function renderReports(data) {
  // Stats
  document.getElementById('rpt-total').textContent  = data.total_inspections || 0;
  document.getElementById('rpt-images').textContent = data.total_images || 0;
  document.getElementById('rpt-videos').textContent = data.total_videos || 0;
  document.getElementById('rpt-success').textContent = `${data.success_rate || 0}%`;
  document.getElementById('rpt-avg-time').textContent = data.average_processing_time_ms ? `${data.average_processing_time_ms.toFixed(0)} ms` : '—';
  document.getElementById('rpt-total-det').textContent = data.total_detections || 0;
  document.getElementById('rpt-sims').textContent = data.total_simulations || 0;

  // Class distribution chart
  renderClassChart(data.class_distribution || {});
}

function renderClassChart(distribution) {
  const container = document.getElementById('rpt-class-chart');
  if (!container) return;

  const entries = Object.entries(distribution).sort(([, a], [, b]) => b - a);

  if (!entries.length) {
    container.innerHTML = `<div class="text-muted" style="font-size:13px;text-align:center;padding:20px">No detection data yet. Run an image inspection first.</div>`;
    return;
  }

  const max = Math.max(...entries.map(([, v]) => v), 1);

  container.innerHTML = entries.map(([cls, cnt], i) => `
    <div class="chart-bar-row">
      <div class="chart-bar-label">${cls.replace(/_/g, ' ')}</div>
      <div class="chart-bar-track">
        <div class="chart-bar-fill" style="width:${(cnt/max*100).toFixed(1)}%;background:${getClassColor(i)}">
          <span class="chart-bar-value">${cnt}</span>
        </div>
      </div>
    </div>
  `).join('');
}
