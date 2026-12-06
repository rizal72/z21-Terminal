import { useState, useEffect, useRef, useCallback } from 'react';

// Camera microphone: raw G.711 A-law frames over a WebSocket, 8000 Hz mono.
// Frames are decoded here and played with scheduled AudioBufferSourceNodes;
// AudioWorklet is avoided because one deployment runs on plain http (LAN).
const SAMPLE_RATE = 8000;
const CUSHION = 0.15;   // seconds of buffer kept ahead of the clock
const MAX_AHEAD = 0.5;  // beyond this the stream is late: drop to catch up
const START_TIMEOUT_MS = 15000; // the camera needs about 3 s; past this, give up

// A-law byte -> float sample in [-1, 1). Sign bit set means positive.
export const alawByteToFloat = (byte) => {
  const a = byte ^ 0x55;
  const segment = (a & 0x70) >> 4;
  let magnitude = (a & 0x0f) << 4;
  if (segment === 0) magnitude += 8;
  else if (segment === 1) magnitude += 0x108;
  else magnitude = (magnitude + 0x108) << (segment - 1);
  const value = (a & 0x80) ? magnitude : -magnitude;
  return value / 32768;
};

// Upsample to the context's rate here, carrying position and last sample across
// frames: letting the browser resample each buffer on its own clicks at every joint.
// Integer positions (units of 1/outRate input samples) so no rounding drift.
export const createUpsampler = (outRate) => {
  let previous = 0;
  let position = 0;
  return (input) => {
    const end = input.length * outRate;
    const output = new Float32Array(Math.ceil((end - position) / SAMPLE_RATE));
    for (let i = 0; i < output.length; i += 1, position += SAMPLE_RATE) {
      const index = Math.floor(position / outRate);
      const from = index === 0 ? previous : input[index - 1];
      output[i] = from + (input[index] - from) * ((position % outRate) / outRate);
    }
    position -= end;
    previous = input[input.length - 1];
    return output;
  };
};

const release = (session) => {
  if (!session) return;
  clearTimeout(session.watchdog);
  try { session.socket?.close(); } catch { /* already closed */ }
  try { session.ctx?.close(); } catch { /* already closed */ }
};

export default function useCameraAudio(audioUrl) {
  const [on, setOn] = useState(false);
  const [connecting, setConnecting] = useState(false);
  const [error, setError] = useState(null);
  const sessionRef = useRef(null);

  const stop = useCallback(() => {
    const session = sessionRef.current;
    sessionRef.current = null; // stale socket events now fail their identity check
    setOn(false);
    setConnecting(false);
    release(session);
  }, []);

  const fail = useCallback((message) => {
    setError(message);
    stop();
  }, [stop]);

  const start = useCallback(() => {
    if (sessionRef.current) return;
    const Ctx = window.AudioContext || window.webkitAudioContext;
    if (!Ctx) {
      setError('Audio not supported');
      return;
    }

    // Must run inside the click handler: iOS Safari only unlocks audio there.
    const ctx = new Ctx();
    ctx.resume().catch(() => {});

    // nextFrame: where the next buffer starts, in whole frames of the context.
    const session = { ctx, socket: null, nextFrame: 0, playing: false, upsample: createUpsampler(ctx.sampleRate) };
    sessionRef.current = session;

    let socket;
    try {
      socket = new WebSocket(audioUrl);
    } catch {
      fail('Audio connection failed');
      return;
    }
    session.socket = socket;
    socket.binaryType = 'arraybuffer';
    // The server keeps retrying a camera that refuses it: without this the
    // button would say "Connecting" forever.
    session.watchdog = setTimeout(() => {
      if (sessionRef.current === session && !session.playing) fail('Audio unavailable');
    }, START_TIMEOUT_MS);

    socket.onmessage = (event) => {
      if (sessionRef.current !== session) return;

      if (typeof event.data === 'string') {
        try {
          const payload = JSON.parse(event.data);
          if (payload?.type === 'error') fail(payload.message || 'Audio error');
        } catch { /* not a protocol message: ignore */ }
        return;
      }

      const bytes = new Uint8Array(event.data);
      if (bytes.length === 0) return;
      const samples = new Float32Array(bytes.length);
      for (let i = 0; i < bytes.length; i += 1) samples[i] = alawByteToFloat(bytes[i]);

      // iOS suspends the context on lock or tab switch and does not resume it.
      if (ctx.state !== 'running') ctx.resume().catch(() => {});

      const rate = ctx.sampleRate;
      const now = Math.ceil(ctx.currentTime * rate);
      // First frame or underrun: restart the schedule with a fresh cushion.
      // Only when the buffer has run dry: topping it up earlier would insert audible gaps.
      if (session.nextFrame <= now) session.nextFrame = now + Math.round(CUSHION * rate);
      // Too far behind the realtime stream: drop this chunk.
      if (session.nextFrame > now + MAX_AHEAD * rate) return;

      const output = session.upsample(samples);
      const buffer = ctx.createBuffer(1, output.length, rate);
      buffer.copyToChannel(output, 0);
      const source = ctx.createBufferSource();
      source.buffer = buffer;
      source.connect(ctx.destination);
      source.start(session.nextFrame / rate);
      session.nextFrame += output.length;

      if (!session.playing) {
        session.playing = true;
        setConnecting(false);
      }
    };

    socket.onclose = () => {
      if (sessionRef.current !== session) return;
      fail(session.playing ? 'Audio connection lost' : 'Audio unavailable');
    };

    setError(null);
    setOn(true);
    setConnecting(true);
  }, [audioUrl, fail]);

  const toggle = useCallback(() => {
    if (sessionRef.current) stop();
    else start();
  }, [start, stop]);

  // Unmount: release without touching state.
  useEffect(() => () => {
    const session = sessionRef.current;
    sessionRef.current = null;
    release(session);
  }, []);

  return { on, connecting, error, toggle, stop };
}
