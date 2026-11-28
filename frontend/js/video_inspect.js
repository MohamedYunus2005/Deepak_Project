/**
 * Battery Assembly Vision - Video Inspection Module
 */

let vidCurrentFile = null;
let vidCurrentJobId = null;
let vidPollInterval = null;
let vidAllDetections = [];

document.addEventListener('DOMContentLoaded', () => {
  const input = document.getElementById('vid-file-input');
  if (input) {
    input.addEventListener('change', handleVidFileSelect);
  }
});

function handleVidFileSelect() {
  const input = document.getElementById('vid-file-input');
  if (!input.files || !input.files[0]) return;

  vidCurrentFile = input.files[0];

  // Show video preview
  const video = document.getElementById('vid-preview');
  const empty = document.getElementById('vid-preview-empty');
  video.src = URL.createObjectURL(vidCurrentFile);
  video.style.display = 'block';
  empty.style.display = 'none';

  // Update zone
  const zone = document.getElementById('vid-upload-zone');
  zone.querySelector('.upload-title').textContent = vidCurrentFile.name;
  zone.querySelector('.upload-subtitle').textContent = `${(vidCurrentFile.size / 1024 / 1024).toFixed(1)} MB`;

  // Enable start button
  document.getElementById('vid-start-btn').disabled = false;
}

async function startVideoProcessing() {
  if (!vidCurrentFile) return;

  const startBtn = document.getElementById('vid-start-btn');
  const stopBtn = document.getElementById('vid-stop-btn');
  const frameInterval = parseInt(document.getElementById('vid-frame-interval').value) || 5;
  const confidence = document.getElementById('vid-confidence').value / 100;

  startBtn.disabled = true;
  stopBtn.disabled = false;
  vidAllDetections = [];

  // Reset progress UI
  document.getElementById('vid-progress-label').textContent = 'Uploading...';
  document.getElementById('vid-progress-pct').textContent = '0%';
  document.getElementById('vid-progress-bar').style.width = '0%';
  document.getElementById('vid-frames-processed').textContent = '0';
  document.getElementById('vid-detections-count').textContent = '0';
  document.getElementById('vid-fps-measured').textContent = '—';
  document.getElementById('vid-results-card').style.display = 'none';

  try {
    const formData = new FormData();
    formData.append('file', vidCurrentFile);
    formData.append('frame_interval', frameInterval);
    formData.append('confidence', confidence);

    const res = await fetch('/api/v1/media/video', {
      method: 'POST',
      body: formData,
    });

    const data = await res.json();

    if (!res.ok) {
      showVideoError(data.detail || 'Failed to start video processing');
      startBtn.disabled = false;
      stopBtn.disabled = true;
      return;
    }

    vidCurrentJobId = data.job_id;
    document.getElementById('vid-progress-label').textContent = 'Processing...';

    // Start polling
    vidPollInterval = setInterval(pollVideoJob, 1500);

  } catch (e) {
    showVideoError(`Upload error: ${e.message}`);
    startBtn.disabled = false;
    stopBtn.disabled = true;
  }
}

async function pollVideoJob() {
  if (!vidCurrentJobId) return;

  try {
    const res = await fetch(`/api/v1/media/jobs/${vidCurrentJobId}`);
    const data = await res.json();

    // Update progress
    const pct = Math.round((data.progress || 0) * 100);
    document.getElementById('vid-progress-pct').textContent = `${pct}%`;
    document.getElementById('vid-progress-bar').style.width = `${pct}%`;
    document.getElementById('vid-frames-processed').textContent = data.frames_processed || 0;
    document.getElementById('vid-detections-count').textContent = data.total_detections || 0;
    if (data.fps_measured) {
      document.getElementById('vid-fps-measured').textContent = data.fps_measured.toFixed(1);
    }

    if (data.status === 'completed') {
      clearInterval(vidPollInterval);
      vidPollInterval = null;
      document.getElementById('vid-progress-label').textContent = 'Completed!';
      document.getElementById('vid-start-btn').disabled = false;
      document.getElementById('vid-stop-btn').disabled = true;
      renderVideoResults(data);
    } else if (data.status === 'failed' || data.status === 'stopped') {
      clearInterval(vidPollInterval);
      vidPollInterval = null;
      document.getElementById('vid-progress-label').textContent = data.status === 'stopped' ? 'Stopped' : 'Failed';
      document.getElementById('vid-start-btn').disabled = false;
      document.getElementById('vid-stop-btn').disabled = true;
      if (data.error) showVideoError(data.error);
    }

  } catch (e) {
    console.error('Poll error:', e);
  }
}

async function stopVideoProcessing() {
  if (!vidCurrentJobId) return;
  try {
    await fetch(`/api/v1/media/jobs/${vidCurrentJobId}/stop`, { method: 'POST' });
  } catch {}
  clearInterval(vidPollInterval);
  vidPollInterval = null;
  document.getElementById('vid-start-btn').disabled = false;
  document.getElementById('vid-stop-btn').disabled = true;
  document.getElementById('vid-progress-label').textContent = 'Stopped';
}

function renderVideoResults(data) {
  const card = document.getElementById('vid-results-card');
  card.style.display = 'block';
  card.classList.add('fade-in');

  // Warning
  const warnEl = document.getElementById('vid-result-warning');
  warnEl.innerHTML = `
    <div class="alert alert-info">
      <div class="alert-icon">ℹ️</div>
      <div>
        Video processed: <strong>${data.frames_processed} frames</strong> |
        Total detections: <strong>${data.total_detections}</strong> |
        Processing time: <strong>${(data.processing_time_ms/1000).toFixed(1)}s</strong> |
        FPS: <strong>${data.fps_measured || '—'}</strong>
      </div>
    </div>
  `;

  // Download button
  const dlBtn = document.getElementById('vid-download-btn');
  if (data.annotated_video_url) {
    dlBtn.href = data.annotated_video_url;
    dlBtn.style.display = 'inline-flex';
    dlBtn.download = `annotated_video_${vidCurrentJobId?.slice(0,8) || 'output'}.mp4`;
  }

  // CSV export button
  document.getElementById('vid-csv-btn').style.display = 'inline-flex';

  // Class counts
  renderClassCounts(data.class_counts || {}, 'vid-class-counts');
}

function showVideoError(msg) {
  const card = document.getElementById('vid-results-card');
  card.style.display = 'block';
  card.innerHTML = `
    <div class="alert alert-danger">
      <div class="alert-icon">❌</div>
      <div><strong>Video Processing Failed</strong><br>${msg}</div>
    </div>
  `;
}

function downloadVideoCSV() {
  if (!vidCurrentJobId) return;
  // Build CSV from job data inline
  alert('Video detection CSV export: Please use the History page to download full reports.');
}
