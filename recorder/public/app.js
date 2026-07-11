const startBtn = document.getElementById('startBtn');
const stopBtn = document.getElementById('stopBtn');
const statusEl = document.getElementById('status');
const framesEl = document.getElementById('frames');
const resultsEl = document.getElementById('results');

const FRAME_INTERVAL_MS = 10_000;
const MAX_DIMENSION = 1024; // downscale before sending, keeps cost + payload down

let stream = null;
let video = null;
let intervalId = null;
let frames = [];

startBtn.addEventListener('click', startRecording);
stopBtn.addEventListener('click', stopRecording);

async function startRecording() {
  frames = [];
  framesEl.innerHTML = '';
  resultsEl.innerHTML = '';
  statusEl.textContent = 'Requesting screen share…';

  stream = await navigator.mediaDevices.getDisplayMedia({ video: true, audio: false });
  video = document.createElement('video');
  video.srcObject = stream;
  await video.play();

  // stop if the user ends sharing from the browser's own UI
  stream.getVideoTracks()[0].addEventListener('ended', stopRecording);

  startBtn.disabled = true;
  stopBtn.disabled = false;
  statusEl.textContent = 'Recording… capturing a frame every 10s.';

  captureFrame(); // grab one immediately so we're not waiting 10s for the first
  intervalId = setInterval(captureFrame, FRAME_INTERVAL_MS);
}

function captureFrame() {
  const canvas = document.createElement('canvas');
  const scale = Math.min(1, MAX_DIMENSION / Math.max(video.videoWidth, video.videoHeight));
  canvas.width = video.videoWidth * scale;
  canvas.height = video.videoHeight * scale;
  const ctx = canvas.getContext('2d');
  ctx.drawImage(video, 0, 0, canvas.width, canvas.height);

  const dataUrl = canvas.toDataURL('image/jpeg', 0.7);
  const frame = { index: frames.length, timestamp: new Date().toISOString(), dataUrl };
  frames.push(frame);

  const img = document.createElement('img');
  img.src = dataUrl;
  framesEl.appendChild(img);

  statusEl.textContent = `Recording… ${frames.length} frame(s) captured.`;
}

async function stopRecording() {
  clearInterval(intervalId);
  stream?.getTracks().forEach((t) => t.stop());
  startBtn.disabled = false;
  stopBtn.disabled = true;

  if (!frames.length) {
    statusEl.textContent = 'No frames captured.';
    return;
  }

  statusEl.textContent = `Stopped. ${frames.length} frame(s) captured. Generating workflows…`;

  try {
    const res = await fetch('/api/generate-workflows', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ frames }),
    });
    const data = await res.json();
    if (data.error) throw new Error(data.error);
    renderWorkflows(data.workflows || []);
    statusEl.textContent = `Done. ${data.workflows?.length ?? 0} workflow(s) found.`;
  } catch (err) {
    statusEl.textContent = `Error: ${err.message}`;
  }
}

function renderWorkflows(workflows) {
  resultsEl.innerHTML = '';
  workflows.forEach((wf) => {
    const div = document.createElement('div');
    div.className = 'workflow';
    const stepsHtml = (wf.steps || []).map((s) => `<li>${escapeHtml(s)}</li>`).join('');
    div.innerHTML = `
      <h3>${escapeHtml(wf.name)}</h3>
      <p>${escapeHtml(wf.summary)}</p>
      <p><strong>General intent:</strong> ${escapeHtml(wf.general_intent || '')}</p>
      <p><strong>Why daily:</strong> ${escapeHtml(wf.why_daily || '')}</p>
      <ol>${stepsHtml}</ol>
    `;
    resultsEl.appendChild(div);
  });
}

function escapeHtml(str) {
  const div = document.createElement('div');
  div.textContent = str;
  return div.innerHTML;
}
