/**
 * Battery Assembly Vision Inspection - Core App
 * Navigation, model status, dashboard loading
 */

const API_BASE = '/api';
let currentPage = 'dashboard';

// ── Page Titles ──────────────────────────────────────
const PAGE_META = {
  dashboard:  { title: 'Dashboard',          subtitle: 'System overview and recent inspections' },
  image:      { title: 'Image Inspection',   subtitle: 'Upload and analyze images with AI detection' },
  video:      { title: 'Video Inspection',   subtitle: 'Process video files frame by frame' },
  live:       { title: 'Live Inspection',    subtitle: 'Real-time webcam object detection (Beta)' },
  history:    { title: 'Detection History',  subtitle: 'All past inspection records' },
  reports:    { title: 'Reports & Analytics',subtitle: 'Aggregate statistics and exports' },
  simulator:  { title: 'Assembly Simulator', subtitle: 'Synthetic battery assembly scenarios [SIMULATED]' },
};

// ── Navigation ───────────────────────────────────────
function navigate(page) {
  // Update URL hash
  window.location.hash = page;

  // Update page visibility
  document.querySelectorAll('.page').forEach(p => p.classList.remove('active'));
  const target = document.getElementById(`page-${page}`);
  if (target) {
    target.classList.add('active');
    target.classList.add('fade-in');
    setTimeout(() => target.classList.remove('fade-in'), 500);
  }

  // Update sidebar
  document.querySelectorAll('.nav-item').forEach(item => {
    item.classList.toggle('active', item.dataset.page === page);
  });

  // Update header
  const meta = PAGE_META[page] || { title: page, subtitle: '' };
  document.getElementById('header-page-title').textContent = meta.title;
  document.getElementById('header-page-subtitle').textContent = meta.subtitle;

  currentPage = page;

  // Trigger page-specific load
  if (page === 'dashboard') loadDashboard();
  if (page === 'history')   loadHistory();
  if (page === 'reports')   loadReports();
}

// ── Clock ────────────────────────────────────────────
function updateClock() {
  const el = document.getElementById('system-clock');
  if (el) {
    const now = new Date();
    el.textContent = now.toLocaleString('en-IN', {
      year: 'numeric', month: 'short', day: '2-digit',
      hour: '2-digit', minute: '2-digit', second: '2-digit',
      hour12: false,
    });
  }
}

// ── Model Status ─────────────────────────────────────
async function checkModelStatus() {
  try {
    const res = await fetch(`${API_BASE}/health`);
    const data = await res.json();

    const dot = document.getElementById('model-status-dot');
    const text = document.getElementById('model-status-text');
    const label = document.getElementById('model-name-label');

    if (data.model_loaded) {
      if (data.model_status === 'battery_model') {
        dot.className = 'status-dot green';
        text.textContent = 'Battery Model';
        text.style.color = 'var(--accent-green)';
      } else {
        dot.className = 'status-dot yellow';
        text.textContent = 'COCO Fallback';
        text.style.color = 'var(--accent-yellow)';
      }
    } else {
      dot.className = 'status-dot red';
      text.textContent = 'No Model';
      text.style.color = 'var(--accent-red)';
    }

    label.textContent = data.model_status || '';
    updateDashboardModel(data);
  } catch (e) {
    console.error('Health check failed:', e);
  }
}

function updateDashboardModel(data) {
  const banner = document.getElementById('dash-model-status-banner');
  const detail = document.getElementById('dash-model-detail');
  if (!banner) return;

  if (!data.model_loaded) {
    banner.innerHTML = `<div class="alert alert-danger"><div class="alert-icon">❌</div><div>No AI model loaded. Detection unavailable.</div></div>`;
  } else if (data.model_status === 'fallback_coco') {
    banner.innerHTML = `<div class="alert alert-warning"><div class="alert-icon">⚠️</div><div>Using YOLOv8n COCO pretrained model (fallback). Place a battery-trained model at <code>models/best.pt</code> for accurate detection.</div></div>`;
  } else {
    banner.innerHTML = `<div class="alert alert-success"><div class="alert-icon">✅</div><div>Custom battery component model loaded and ready.</div></div>`;
  }

  detail.textContent = `Python ${data.python_version || ''} | Service: ${data.service || ''}`;
}

// ── Dashboard Load ───────────────────────────────────
async function loadDashboard() {
  // Load summary stats
  try {
    const res = await fetch(`${API_BASE}/v1/reports`);
    const data = await res.json();

    document.getElementById('dash-total-inspections').textContent = data.total_inspections || 0;
    document.getElementById('dash-total-detections').textContent = data.total_detections || 0;
    document.getElementById('dash-total-images').textContent = data.total_images || 0;
    document.getElementById('dash-total-videos').textContent = data.total_videos || 0;
  } catch (e) { /* silent */ }

  // Load recent history
  try {
    const res = await fetch(`${API_BASE}/v1/history?limit=10`);
    const data = await res.json();
    renderDashHistory(data.entries || []);
  } catch (e) { /* silent */ }

  // Check webcam
  checkWebcamAvailable();
}

function renderDashHistory(entries) {
  const tbody = document.getElementById('dash-history-tbody');
  if (!entries.length) {
    tbody.innerHTML = `<tr><td colspan="7" class="text-muted" style="text-align:center;padding:24px">No inspections yet.</td></tr>`;
    return;
  }

  tbody.innerHTML = entries.map(e => `
    <tr>
      <td class="text-mono text-xs">${e.inspection_id}</td>
      <td style="color:var(--text-secondary);font-size:12px">${formatTime(e.timestamp)}</td>
      <td style="max-width:140px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap" title="${e.input_file}">${e.input_file}</td>
      <td>${typeBadge(e.input_type)}</td>
      <td class="text-teal text-mono">${e.total_detections}</td>
      <td class="text-mono">${(e.processing_time_ms || 0).toFixed(0)}</td>
      <td>${statusBadge(e.status)}</td>
    </tr>
  `).join('');
}

// ── Webcam Check ─────────────────────────────────────
async function checkWebcamAvailable() {
  const dot = document.getElementById('webcam-sys-dot');
  const label = document.getElementById('webcam-sys-label');
  try {
    if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
      throw new Error('API not available');
    }
    // Just check if the API is available, don't request access yet
    const devices = await navigator.mediaDevices.enumerateDevices();
    const hasCamera = devices.some(d => d.kind === 'videoinput');
    if (hasCamera) {
      dot.className = 'status-dot green';
      label.textContent = 'Webcam: Available';
    } else {
      dot.className = 'status-dot yellow';
      label.textContent = 'Webcam: No camera found';
    }
  } catch {
    dot.className = 'status-dot red';
    label.textContent = 'Webcam: Unavailable';
  }
}

// ── Helpers ───────────────────────────────────────────
function formatTime(ts) {
  if (!ts) return '—';
  try {
    return new Date(ts).toLocaleString('en-IN', { dateStyle: 'medium', timeStyle: 'short' });
  } catch { return ts; }
}

function statusBadge(status) {
  const map = {
    success: '<span class="badge badge-success">✓ Success</span>',
    failed:  '<span class="badge badge-danger">✗ Failed</span>',
    partial: '<span class="badge badge-warning">⚡ Partial</span>',
  };
  return map[status] || `<span class="badge badge-muted">${status}</span>`;
}

function typeBadge(type) {
  const map = {
    image:     '<span class="badge badge-info">🖼️ Image</span>',
    video:     '<span class="badge badge-teal">🎬 Video</span>',
    simulator: '<span class="badge" style="background:rgba(123,92,245,0.15);color:var(--accent-purple)">🔬 Sim</span>',
    webcam:    '<span class="badge badge-success">📸 Live</span>',
  };
  return map[type] || `<span class="badge badge-muted">${type}</span>`;
}

function getClassColor(idx) {
  const colors = [
    '#00d4b4','#0096ff','#ff7b3a','#00e676',
    '#c800ff','#ffc107','#0064ff','#ff4757',
    '#64ffda','#ffeb3b',
  ];
  return colors[idx % colors.length];
}

function renderClassCounts(counts, containerId) {
  const el = document.getElementById(containerId);
  if (!el) return;
  const entries = Object.entries(counts);
  if (!entries.length) {
    el.innerHTML = '<span class="text-muted" style="font-size:12px">No components detected</span>';
    return;
  }
  el.innerHTML = entries.map(([cls, cnt], i) => `
    <div class="class-pill">
      <div class="class-pill-dot" style="background:${getClassColor(i)}"></div>
      <span class="class-pill-name">${cls.replace(/_/g,' ')}</span>
      <span class="class-pill-count">${cnt}</span>
    </div>
  `).join('');
}

// ── Init ─────────────────────────────────────────────
document.addEventListener('DOMContentLoaded', () => {
  // Start clock
  updateClock();
  setInterval(updateClock, 1000);

  // Check model status
  checkModelStatus();
  setInterval(checkModelStatus, 30000);

  // Handle hash routing
  const hash = window.location.hash.replace('#', '');
  if (hash && PAGE_META[hash]) {
    navigate(hash);
  } else {
    navigate('dashboard');
  }

  // Drag/drop support for upload zones
  document.querySelectorAll('.upload-zone').forEach(zone => {
    zone.addEventListener('dragover', e => {
      e.preventDefault();
      zone.classList.add('drag-over');
    });
    zone.addEventListener('dragleave', () => zone.classList.remove('drag-over'));
    zone.addEventListener('drop', e => {
      e.preventDefault();
      zone.classList.remove('drag-over');
      const files = e.dataTransfer.files;
      if (files.length > 0) {
        const input = zone.querySelector('input[type="file"]');
        if (input) {
          const dt = new DataTransfer();
          dt.items.add(files[0]);
          input.files = dt.files;
          input.dispatchEvent(new Event('change'));
        }
      }
    });
  });
});
