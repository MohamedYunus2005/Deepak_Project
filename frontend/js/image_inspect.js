/**
 * Battery Assembly Vision - Image Inspection Module
 */

let imgCurrentFile = null;
let imgCurrentResult = null;
let imgAnnotatedUrl = null;
let imgJsonUrl = null;
let imgCsvUrl = null;

// File input handler
document.addEventListener('DOMContentLoaded', () => {
  const input = document.getElementById('img-file-input');
  if (input) {
    input.addEventListener('change', handleImgFileSelect);
  }
});

function handleImgFileSelect() {
  const input = document.getElementById('img-file-input');
  if (!input.files || !input.files[0]) return;

  imgCurrentFile = input.files[0];
  const runBtn = document.getElementById('img-run-btn');
  runBtn.disabled = false;

  // Show preview
  const reader = new FileReader();
  reader.onload = (e) => {
    const box = document.getElementById('img-original-box');
    box.innerHTML = `
      <img src="${e.target.result}" alt="Original" style="max-width:100%;max-height:400px;object-fit:contain" />
    `;
    document.getElementById('img-original-view').src = e.target.result;
  };
  reader.readAsDataURL(imgCurrentFile);

  // Update zone label
  const zone = document.getElementById('img-upload-zone');
  zone.querySelector('.upload-title').textContent = imgCurrentFile.name;
  zone.querySelector('.upload-subtitle').textContent = `${(imgCurrentFile.size / 1024).toFixed(1)} KB`;

  // Load model warning
  loadImageModelWarning();
}

async function loadImageModelWarning() {
  try {
    const res = await fetch('/api/models');
    const data = await res.json();
    const model = data.models[0];
    const el = document.getElementById('img-model-warning');
    if (model && model.warning) {
      el.innerHTML = `<div class="alert alert-warning mb-16"><div class="alert-icon">⚠️</div><div>${model.warning}</div></div>`;
    } else {
      el.innerHTML = '';
    }
  } catch {}
}

async function runImageDetection() {
  if (!imgCurrentFile) return;

  const runBtn = document.getElementById('img-run-btn');
  const loading = document.getElementById('img-loading');
  const confidence = document.getElementById('img-confidence').value / 100;

  runBtn.disabled = true;
  loading.classList.add('active');

  try {
    const formData = new FormData();
    formData.append('file', imgCurrentFile);
    formData.append('confidence', confidence);

    const res = await fetch('/api/v1/media/image', {
      method: 'POST',
      body: formData,
    });

    const data = await res.json();

    if (!res.ok) {
      showImageError(data.detail || 'Detection failed');
      return;
    }

    imgCurrentResult = data;
    imgAnnotatedUrl = data.annotated_url;
    imgJsonUrl = data.json_export_url;
    imgCsvUrl = data.csv_export_url;

    renderImageResults(data);

  } catch (e) {
    showImageError(`Network error: ${e.message}`);
  } finally {
    runBtn.disabled = false;
    loading.classList.remove('active');
  }
}

function renderImageResults(data) {
  const panel = document.getElementById('img-results-panel');
  panel.style.display = 'block';
  panel.classList.add('fade-in');

  // Warning
  const warnEl = document.getElementById('img-result-warning');
  if (data.warning) {
    warnEl.innerHTML = `<div class="alert alert-warning"><div class="alert-icon">⚠️</div><div>${data.warning}</div></div>`;
  } else {
    warnEl.innerHTML = '';
  }

  // Summary grid
  const summaryGrid = document.getElementById('img-summary-grid');
  summaryGrid.innerHTML = `
    <div style="background:var(--bg-elevated);padding:14px;border-radius:8px;text-align:center">
      <div class="text-teal" style="font-size:28px;font-weight:800;font-family:var(--font-mono)">${data.total_detections}</div>
      <div class="text-muted text-sm">Detections</div>
    </div>
    <div style="background:var(--bg-elevated);padding:14px;border-radius:8px;text-align:center">
      <div class="text-blue" style="font-size:28px;font-weight:800;font-family:var(--font-mono)">${Object.keys(data.class_counts || {}).length}</div>
      <div class="text-muted text-sm">Classes Found</div>
    </div>
    <div style="background:var(--bg-elevated);padding:14px;border-radius:8px;text-align:center">
      <div class="text-orange" style="font-size:28px;font-weight:800;font-family:var(--font-mono)">${(data.processing_time_ms || 0).toFixed(0)}<span style="font-size:14px">ms</span></div>
      <div class="text-muted text-sm">Process Time</div>
    </div>
    <div style="background:var(--bg-elevated);padding:14px;border-radius:8px;text-align:center">
      <div style="font-size:28px;font-weight:800;font-family:var(--font-mono);color:${data.status === 'success' ? 'var(--accent-green)' : 'var(--accent-red)'}">
        ${data.status === 'success' ? '✓' : '✗'}
      </div>
      <div class="text-muted text-sm">${data.status}</div>
    </div>
  `;

  // Annotated image
  if (data.annotated_url) {
    const annotImg = document.getElementById('img-annotated-view');
    annotImg.src = data.annotated_url;
    annotImg.style.display = 'block';
  }

  // Class counts
  renderClassCounts(data.class_counts || {}, 'img-class-counts');

  // Detections table
  const tbody = document.getElementById('img-detections-tbody');
  const dets = data.detections || [];
  if (!dets.length) {
    tbody.innerHTML = `<tr><td colspan="4" class="text-muted" style="text-align:center;padding:16px">No detections above confidence threshold.</td></tr>`;
  } else {
    tbody.innerHTML = dets.map((d, i) => `
      <tr>
        <td class="text-muted">${i + 1}</td>
        <td>
          <span style="display:inline-flex;align-items:center;gap:6px">
            <span style="width:8px;height:8px;border-radius:50%;background:${getClassColor(d.class_id)};display:inline-block"></span>
            ${(d.class_name || '').replace(/_/g, ' ')}
          </span>
        </td>
        <td>
          <div style="display:flex;align-items:center;gap:8px">
            <div style="width:60px;height:4px;background:var(--bg-elevated);border-radius:2px;overflow:hidden">
              <div style="width:${(d.confidence*100).toFixed(0)}%;height:100%;background:var(--grad-teal);border-radius:2px"></div>
            </div>
            <span class="text-mono text-sm">${(d.confidence * 100).toFixed(1)}%</span>
          </div>
        </td>
        <td class="text-mono text-xs" style="color:var(--text-secondary)">
          [${d.x1.toFixed(0)},${d.y1.toFixed(0)}] → [${d.x2.toFixed(0)},${d.y2.toFixed(0)}]
        </td>
      </tr>
    `).join('');
  }

  // Enable download buttons
  document.getElementById('img-download-btn').disabled = !data.annotated_url;
  document.getElementById('img-json-btn').disabled = !data.json_export_url;
  document.getElementById('img-csv-btn').disabled = !data.csv_export_url;

  // Scroll to results
  panel.scrollIntoView({ behavior: 'smooth', block: 'start' });
}

function showImageError(msg) {
  const panel = document.getElementById('img-results-panel');
  panel.style.display = 'block';
  panel.innerHTML = `
    <div class="alert alert-danger">
      <div class="alert-icon">❌</div>
      <div><strong>Detection Failed</strong><br>${msg}</div>
    </div>
  `;
}

function downloadAnnotated() {
  if (!imgAnnotatedUrl) return;
  const a = document.createElement('a');
  a.href = imgAnnotatedUrl;
  a.download = `annotated_${Date.now()}.jpg`;
  a.click();
}

function downloadJSON() {
  if (!imgJsonUrl) return;
  window.location.href = imgJsonUrl;
}

function downloadCSV() {
  if (!imgCsvUrl) return;
  window.location.href = imgCsvUrl;
}
