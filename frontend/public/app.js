const OFFER_URL = location.origin.replace(/\/$/, '') + '/api/offer';
const connectBtn = document.getElementById('connect');
const statusEl = document.getElementById('status');
const remoteAudio = document.getElementById('remoteAudio');
const bar = document.getElementById('bar');

let pc, micStream;

async function waitForIce(pc) {
  if (pc.iceGatheringState === 'complete') return;
  await new Promise(resolve => {
    function check() {
      if (pc.iceGatheringState === 'complete') {
        pc.removeEventListener('icegatheringstatechange', check);
        resolve();
      }
    }
    pc.addEventListener('icegatheringstatechange', check);
  });
}

async function setupAudioWorklet(stream) {
  const audioCtx = new (window.AudioContext || window.webkitAudioContext)();
  await audioCtx.audioWorklet.addModule('./audio-worklet-processor.js');
  const src = audioCtx.createMediaStreamSource(stream);
  const meterNode = new AudioWorkletNode(audioCtx, 'level-meter');
  meterNode.port.onmessage = (e) => {
    const pct = Math.min(1, e.data.rms * 6) * 100;
    bar.style.width = `${pct}%`;
  };
  src.connect(meterNode);
  // no connection to destination needed for metering
}

connectBtn.onclick = async () => {
  connectBtn.disabled = true;
  statusEl.textContent = 'requesting mic...';
  micStream = await navigator.mediaDevices.getUserMedia({ audio: true, video: false });
  await setupAudioWorklet(micStream);

  pc = new RTCPeerConnection({ iceServers: [{ urls: 'stun:stun.l.google.com:19302' }] });
  micStream.getTracks().forEach(t => pc.addTrack(t, micStream));
  pc.ontrack = (e) => { remoteAudio.srcObject = e.streams[0]; };
  pc.onconnectionstatechange = () => { statusEl.textContent = pc.connectionState; };

  const offer = await pc.createOffer({ offerToReceiveAudio: true });
  await pc.setLocalDescription(offer);
  await waitForIce(pc);

  statusEl.textContent = 'signaling...';
  const res = await fetch(OFFER_URL, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ sdp: pc.localDescription.sdp, type: pc.localDescription.type })
  });
  const answer = await res.json();
  await pc.setRemoteDescription(answer);
  statusEl.textContent = 'connected';
};
