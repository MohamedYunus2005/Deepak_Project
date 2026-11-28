/**
 * Battery Assembly Vision - Assembly Simulator Module
 */

const SCENARIO_DESCS = {
  normal:            'All expected components present and correctly positioned.',
  missing_component: 'BMS board is absent from the assembly.',
  rotated:           'Battery cell detected at unexpected orientation angle.',
  wrong_sequence:    'Connectors installed before battery module - sequence violation.',
};

// Update description when scenario changes
document.addEventListener('DOMContentLoaded', () => {
  const sel = document.getElementById('sim-scenario');
  if (sel) {
    sel.addEventListener('change', () => {
      const desc = document.getElementById('sim-scenario-desc');
      desc.textContent = SCENARIO_DESCS[sel.value] || '';
    });
  }
});

async function runSimulator() {
  const scenario = document.getElementById('sim-scenario').value;
  const loading = document.getElementById('sim-loading');
  const resultCard = document.getElementById('sim-result-card');

  loading.classList.add('active');
  resultCard.style.display = 'none';

  try {
    const res = await fetch('/api/v1/simulator/run', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ scenario }),
    });

    const data = await res.json();

    if (!res.ok) {
      alert('Simulator error: ' + (data.detail || 'Unknown error'));
      return;
    }

    renderSimulatorResult(data);

  } catch (e) {
    alert('Simulator failed: ' + e.message);
  } finally {
    loading.classList.remove('active');
  }
}

function renderSimulatorResult(data) {
  const resultCard = document.getElementById('sim-result-card');
  resultCard.style.display = 'block';
  resultCard.classList.add('fade-in');

  // Status banner
  const statusBanner = document.getElementById('sim-status-banner');
  const statusColors = { PASS: 'success', FAIL: 'danger', WARN: 'warning' };
  const statusColor = statusColors[data.expected_status] || 'info';
  const statusEmoji = { PASS: '✅', FAIL: '❌', WARN: '⚠️' }[data.expected_status] || 'ℹ️';
  statusBanner.innerHTML = `
    <div class="alert alert-${statusColor}">
      <div class="alert-icon">${statusEmoji}</div>
      <div>
        <strong>Scenario: ${data.scenario_label}</strong><br>
        ${data.description}<br>
        <span class="badge badge-${statusColor}" style="margin-top:6px">Expected Status: ${data.expected_status}</span>
      </div>
    </div>
    <div class="alert alert-sim">
      <div class="alert-icon">🔬</div>
      <div style="font-size:12px">${data.simulation_warning}</div>
    </div>
  `;

  // Fault info
  const faultEl = document.getElementById('sim-fault-info');
  if (data.fault_description) {
    faultEl.innerHTML = `<div class="badge badge-danger" style="margin-bottom:8px">⚠️ Fault: ${data.fault_description}</div>`;
  } else {
    faultEl.innerHTML = '';
  }

  // Class counts
  renderClassCounts(data.class_counts || {}, 'sim-class-counts');

  // Missing components
  const missingEl = document.getElementById('sim-missing-info');
  if (data.missing_components && data.missing_components.length > 0) {
    missingEl.innerHTML = `
      <div class="card-title">❌ Missing Components</div>
      <div class="class-counts-grid">
        ${data.missing_components.map(c => `
          <div class="class-pill" style="border-color:rgba(255,71,87,0.3);background:rgba(255,71,87,0.08)">
            <div class="class-pill-dot" style="background:var(--accent-red)"></div>
            <span class="class-pill-name" style="color:var(--accent-red)">${c.replace(/_/g,' ')}</span>
          </div>
        `).join('')}
      </div>
    `;
  } else {
    missingEl.innerHTML = '';
  }

  // Draw canvas
  drawSimulatorCanvas(data);
}

function drawSimulatorCanvas(data) {
  const canvas = document.getElementById('simulator-canvas');
  const ctx = canvas.getContext('2d');
  const W = canvas.width;
  const H = canvas.height;

  // Background
  ctx.fillStyle = '#0a0e1a';
  ctx.fillRect(0, 0, W, H);

  // Grid lines
  ctx.strokeStyle = 'rgba(255,255,255,0.03)';
  ctx.lineWidth = 1;
  for (let x = 0; x < W; x += 40) {
    ctx.beginPath(); ctx.moveTo(x, 0); ctx.lineTo(x, H); ctx.stroke();
  }
  for (let y = 0; y < H; y += 40) {
    ctx.beginPath(); ctx.moveTo(0, y); ctx.lineTo(W, y); ctx.stroke();
  }

  // Header bar
  ctx.fillStyle = '#0f1626';
  ctx.fillRect(0, 0, W, 36);
  ctx.fillStyle = '#00d4b4';
  ctx.font = 'bold 13px Inter, sans-serif';
  ctx.fillText(`Battery Assembly Simulator · Scenario: ${data.scenario_label}`, 12, 24);

  // Status badge
  const statusColors = { PASS: '#00e676', FAIL: '#ff4757', WARN: '#ffc107' };
  const statusColor = statusColors[data.expected_status] || '#8892a4';
  ctx.fillStyle = statusColor + '33';
  ctx.beginPath();
  ctx.roundRect(W - 100, 8, 88, 22, 4);
  ctx.fill();
  ctx.fillStyle = statusColor;
  ctx.font = 'bold 11px Inter, sans-serif';
  ctx.textAlign = 'center';
  ctx.fillText(data.expected_status, W - 56, 23);
  ctx.textAlign = 'left';

  // Draw detection boxes
  const detections = data.detections || [];
  for (const det of detections) {
    const x1 = det.x1, y1 = det.y1 + 36;
    const x2 = det.x2, y2 = det.y2 + 36;
    const color = det.color || '#00d4b4';

    // Fill
    ctx.fillStyle = color + '18';
    ctx.beginPath();
    ctx.roundRect(x1, y1, x2 - x1, y2 - y1, 4);
    ctx.fill();

    // Border
    ctx.strokeStyle = color;
    ctx.lineWidth = 2;
    ctx.setLineDash([]);
    ctx.beginPath();
    ctx.roundRect(x1, y1, x2 - x1, y2 - y1, 4);
    ctx.stroke();

    // Label background
    const label = `${det.class_name.replace(/_/g, ' ')}: ${(det.confidence * 100).toFixed(0)}%`;
    ctx.font = 'bold 11px Inter, sans-serif';
    const tw = ctx.measureText(label).width;
    ctx.fillStyle = color;
    ctx.beginPath();
    ctx.roundRect(x1, Math.max(36, y1 - 20), tw + 10, 18, 3);
    ctx.fill();
    ctx.fillStyle = '#0a0e1a';
    ctx.fillText(label, x1 + 5, Math.max(36, y1 - 20) + 13);
  }

  // Simulation watermark
  ctx.fillStyle = 'rgba(123,92,245,0.08)';
  ctx.font = 'bold 48px Inter, sans-serif';
  ctx.fillStyle = 'rgba(123,92,245,0.06)';
  ctx.textAlign = 'center';
  ctx.save();
  ctx.translate(W / 2, H / 2);
  ctx.rotate(-Math.PI / 8);
  ctx.fillText('SIMULATED', 0, 0);
  ctx.restore();
  ctx.textAlign = 'left';

  // Footer
  ctx.fillStyle = '#0f1626';
  ctx.fillRect(0, H - 24, W, 24);
  ctx.fillStyle = '#4a5568';
  ctx.font = '10px JetBrains Mono, monospace';
  ctx.fillText(`⚠️ SIMULATED DATA – Not real AI inference | Processing: ${data.processing_time_ms}ms | Seed: ${data.seed}`, 10, H - 8);
}
