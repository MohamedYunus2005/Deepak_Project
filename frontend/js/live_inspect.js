/**
 * Battery Assembly Vision - Live Webcam Inspection Module
 */

let webcamStream = null;
let webcamInterval = null;
let webcamRunning = false;
let liveFrameCount = 0;
let liveFrameStart = Date.now();

async function startWebcam() {
  const startBtn = document.getElementById('webcam-start-btn');
  const stopBtn = document.getElementById('webcam-stop-btn');
  const video = document.getElementById('webcam-video');
  const canvas = document.getElementById('webcam-canvas');
  const empty = document.getElementById('webcam-empty');
  const statusBar = document.getElementById('webcam-status-bar');

  try {
    webcamStream = await navigator.mediaDevices.getUserMedia({
      video: { width: { ideal: 640 }, height: { ideal: 480 } },
      audio: false,
    });

    video.srcObject = webcamStream;
    video.style.display = 'none'; // hide raw; show annotated canvas
    canvas.style.display = 'block';
    empty.style.display = 'none';

    statusBar.style.display = 'flex';
    statusBar.innerHTML = `<div class="alert-icon">✅</div><div>Camera active. Running live detection...</div>`;

    startBtn.disabled = true;
    stopBtn.disabled = false;
    webcamRunning = true;
    liveFrameCount = 0;
    liveFrameStart = Date.now();

    // Wait for video to be ready
    video.onloadedmetadata = () => {
      canvas.width = video.videoWidth;
      canvas.height = video.videoHeight;
      startLiveDetection(video, canvas);
    };

  } catch (e) {
    statusBar.style.display = 'flex';
    statusBar.className = 'alert alert-danger mb-8';
    statusBar.innerHTML = `
      <div class="alert-icon">❌</div>
      <div><strong>Camera Access Denied</strong><br>${e.message}<br>
      <small>Allow camera access in browser settings and try again.</small></div>
    `;
    empty.style.display = 'flex';
  }
}

function startLiveDetection(video, canvas) {
  const ctx = canvas.getContext('2d');
  const confidence = () => document.getElementById('live-confidence').value / 100;

  async function processFrame() {
    if (!webcamRunning) return;

    // Draw current frame to canvas
    ctx.drawImage(video, 0, 0, canvas.width, canvas.height);

    try {
      // Convert canvas to blob
      const blob = await new Promise(resolve => canvas.toBlob(resolve, 'image/jpeg', 0.7));
      const formData = new FormData();
      formData.append('file', blob, 'frame.jpg');
      formData.append('confidence', confidence());

      const res = await fetch('/api/v1/media/image', {
        method: 'POST',
        body: formData,
      });

      if (res.ok) {
        const data = await res.json();
        liveFrameCount++;

        // Draw annotated frame if available
        if (data.annotated_url) {
          const img = new Image();
          img.onload = () => ctx.drawImage(img, 0, 0, canvas.width, canvas.height);
          img.src = data.annotated_url + `?t=${Date.now()}`;
        }

        // Update stats
        document.getElementById('live-det-count').textContent = data.total_detections || 0;
        const elapsed = (Date.now() - liveFrameStart) / 1000;
        const fps = elapsed > 0 ? (liveFrameCount / elapsed).toFixed(1) : '0';
        document.getElementById('live-fps').textContent = fps;

        renderClassCounts(data.class_counts || {}, 'live-class-counts');
      }
    } catch (e) {
      // silent - continue on error
    }

    // Schedule next frame (rate limited to avoid overwhelming server)
    if (webcamRunning) {
      webcamInterval = setTimeout(processFrame, 500); // 2fps max
    }
  }

  processFrame();
}

function stopWebcam() {
  webcamRunning = false;
  if (webcamInterval) {
    clearTimeout(webcamInterval);
    webcamInterval = null;
  }
  if (webcamStream) {
    webcamStream.getTracks().forEach(track => track.stop());
    webcamStream = null;
  }

  const video = document.getElementById('webcam-video');
  const canvas = document.getElementById('webcam-canvas');
  const empty = document.getElementById('webcam-empty');
  const statusBar = document.getElementById('webcam-status-bar');

  video.style.display = 'none';
  canvas.style.display = 'none';
  empty.style.display = 'flex';
  statusBar.style.display = 'none';

  document.getElementById('webcam-start-btn').disabled = false;
  document.getElementById('webcam-stop-btn').disabled = true;
}
