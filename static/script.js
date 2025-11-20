// static/script.js
let video, canvas, ctx, stream;
let photos = [];
let recognizing = false;
let cameraReady = false;

// Initialize camera but DO NOT start recognition loop automatically
async function initCamera() {
  video = document.getElementById('video');
  canvas = document.getElementById('canvas');
  ctx = canvas.getContext('2d');

  try {
    stream = await navigator.mediaDevices.getUserMedia({ video: true });
    video.srcObject = stream;
    await video.play();
    cameraReady = true;
    console.log('[camera] stream started');
  } catch (err) {
    cameraReady = false;
    console.error('[camera] init error:', err);
    Swal.fire('Camera Error', 'Unable to access camera. Please allow permissions or check device.', 'error');
  }

  // Enable buttons after camera attempt
  const startBtn = document.getElementById('startBtn');
  const manualBtn = document.getElementById('manualBtn');
  if (startBtn) startBtn.disabled = false;
  if (manualBtn) manualBtn.disabled = false;
}

// Capture current frame from video to canvas and return dataURL
function capture() {
  if (!cameraReady || !video || !ctx) {
    console.warn('[capture] camera not ready');
    Swal.fire('Camera not ready', 'Please allow camera access and wait a moment.', 'warning');
    return null;
  }

  canvas.width = video.videoWidth || 640;
  canvas.height = video.videoHeight || 480;
  ctx.drawImage(video, 0, 0, canvas.width, canvas.height);
  return canvas.toDataURL('image/jpeg');
}

// Single-shot recognition on button click
async function startRecognition() {
  if (recognizing) {
    console.log('[recognition] already in progress');
    return;
  }

  if (!cameraReady) {
    Swal.fire('Camera not ready', 'Please allow camera access and try again.', 'warning');
    return;
  }

  const startBtn = document.getElementById('startBtn');
  recognizing = true;
  if (startBtn) {
    startBtn.disabled = true;
    startBtn.innerText = 'Recognizing...';
  }

  try {
    const img = capture();
    if (!img) throw new Error('Failed to capture image');

    const res = await fetch('/api/recognize', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ image: img })
    }).then(r => r.json());

    const result = document.getElementById('result');
    const msg = document.getElementById('msg');
    const details = document.getElementById('details');
    result.classList.remove('hidden');

    if (res.success && res.recognized) {
      // Success: Face matched + attendance marked
      msg.innerHTML = `Welcome <span class="text-green-600 font-bold">${res.details.name}</span>`;
      details.innerHTML = `
        ${res.details.degree} • ${res.details.section} • ${res.details.roll}<br>
        <span class="text-sm text-gray-700 font-medium">${res.attendance.message}</span>
      `;
    } 
    else if (res.success && !res.recognized) {
      // Known but no class running or not recognized
      await Swal.fire({
        title: "Cannot Mark Attendance",
        text: res.message || "No class is running right now or face not clear.",
        icon: "info",
        confirmButtonText: "OK"
      });
      msg.innerHTML = `<span class="text-orange-600">Not Marked</span>`;
      details.innerHTML = `<span class="text-sm text-gray-600">${res.message || "Try again during class time"}</span>`;
    }
    else {
      // Unknown student
      await Swal.fire({
        title: "Not Enrolled",
        text: res.message || "Your face is not in the system.",
        icon: "warning",
        showCancelButton: true,
        confirmButtonText: "Enroll Now",
        cancelButtonText: "Close"
      }).then((r) => {
        if (r.isConfirmed) openEnrollModal();
      });
      msg.innerHTML = `<span class="text-red-600">Not Recognized</span>`;
      details.innerHTML = `<span class="text-sm">Ask admin to enroll you</span>`;
    }
  } catch (err) {
    console.error('[recognition] error:', err);
    Swal.fire('Error', 'Recognition failed. Please try again.', 'error');
    document.getElementById('msg').innerHTML = '<span class="text-red-600">Error</span>';
    document.getElementById('details').innerHTML = 'Check internet or camera';
  } finally {
    recognizing = false;
    if (startBtn) {
      startBtn.disabled = false;
      startBtn.innerText = 'Start Face Recognition';
    }
  }
}

// Manual Attendance (Admin only)
async function manualAttendance() {
  const { value: formValues } = await Swal.fire({
    title: "Manual Attendance",
    html: `
      <input id="roll" class="swal2-input" placeholder="Roll Number" required>
      <input id="pass" type="password" class="swal2-input" placeholder="Admin Password" required>
    `,
    showCancelButton: true,
    confirmButtonText: "Mark Attendance",
    preConfirm: () => {
      const roll = document.getElementById('roll').value.trim();
      const pass = document.getElementById('pass').value;
      if (!roll || !pass) {
        Swal.showValidationMessage('Both fields are required');
        return false;
      }
      return { roll, password: pass };
    }
  });

  if (!formValues) return;

  const res = await fetch('/api/manual_attendance', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(formValues)
  }).then(r => r.json());

  Swal.fire(
    res.success ? "Success" : "Failed",
    res.message || "Something went wrong",
    res.success ? "success" : "error"
  );
}

function openAdmin() {
  window.location.href = "/admin";
}

// === ENROLLMENT MODAL ===
let photoCount = 0;

async function openEnrollModal() {
  document.getElementById('enrollModal').classList.remove('hidden');
  photos = [];
  photoCount = 0;
  document.getElementById('photoPreview').innerHTML = '';
  await loadDropdowns();
}

function closeEnroll() {
  document.getElementById('enrollModal').classList.add('hidden');
}

async function loadDropdowns() {
  try {
    const [degRes, secRes] = await Promise.all([
      fetch('/api/admin/degrees').then(r => r.json()),
      fetch('/api/admin/sections').then(r => r.json())
    ]);
    const degSelect = document.getElementById('degree');
    const secSelect = document.getElementById('section');
    degSelect.innerHTML = '<option value="">Select Degree</option>' + 
      degRes.degrees.map(d => `<option>${d}</option>`).join('');
    secSelect.innerHTML = '<option value="">Select Section</option>' + 
      secRes.sections.map(s => `<option>${s}</option>`).join('');
  } catch (err) {
    console.error('[loadDropdowns] failed', err);
    Swal.fire('Error', 'Failed to load degrees/sections', 'error');
  }
}

function capturePhoto() {
  if (photoCount >= 4) {
    Swal.fire('Done', 'All 4 photos captured!', 'success');
    return;
  }
  const img = capture();
  if (!img) return;

  photos.push(img);
  photoCount++;
  const preview = document.getElementById('photoPreview');
  preview.innerHTML += `<img src="${img}" class="w-32 h-32 object-cover rounded-lg shadow m-1 inline-block">`;

  if (photoCount === 4) {
    Swal.fire('Ready!', 'All 4 photos captured. Now submit.', 'success');
  }
}

async function submitEnrollment() {
  if (photos.length !== 4) {
    return Swal.fire('Incomplete', 'You must capture exactly 4 photos', 'error');
  }

  const name = document.getElementById('name').value.trim();
  const roll = document.getElementById('roll').value.trim();
  const degree = document.getElementById('degree').value;
  const section = document.getElementById('section').value;
  const pass = document.getElementById('adminPassEnroll').value;

  if (!name || !roll || !degree || !section || !pass) {
    return Swal.fire('Error', 'All fields are required including admin password', 'error');
  }

  const payload = { password: pass, name, roll, degree, section, images: photos };

  const res = await fetch('/api/enroll', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload)
  }).then(r => r.json());

  Swal.fire(
    res.success ? "Enrolled!" : "Failed",
    res.message,
    res.success ? "success" : "error"
  );

  if (res.success) {
    closeEnroll();
    photos = [];
    photoCount = 0;
  }
}

// Initialize camera when page loads
window.addEventListener('load', () => {
  const startBtn = document.getElementById('startBtn');
  const manualBtn = document.getElementById('manualBtn');
  if (startBtn) startBtn.disabled = true;
  if (manualBtn) manualBtn.disabled = true;
  initCamera();
});