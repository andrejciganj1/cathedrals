// Procedural Web Audio soundscape: exterior breeze, interior cathedral room tone, and footsteps
// with a synthesised cathedral convolution reverb. No external audio files.
import { TUNING } from "../tuning.js";
import { audioMix } from "../sim/audio.js";
import { adapt } from "../sim/exposure.js";

// Deterministic-ish fast PRNG so noise buffers are smooth and reproducible.
function mulberry32(seed) {
  let a = seed >>> 0;
  return () => {
    a = (a + 0x6d2b79f5) >>> 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

// Looping pink-ish noise buffer (Paul Kellet's filter) for soft natural wind and room air.
function makeNoiseBuffer(ctx, seconds, seed, brown = false) {
  const len = Math.floor(ctx.sampleRate * seconds);
  const buf = ctx.createBuffer(1, len, ctx.sampleRate);
  const data = buf.getChannelData(0);
  const rand = mulberry32(seed);
  if (brown) {
    let last = 0;
    for (let i = 0; i < len; i++) {
      const white = rand() * 2 - 1;
      last = (last + 0.02 * white) / 1.02;
      data[i] = last * 3.2;
    }
  } else {
    let b0 = 0, b1 = 0, b2 = 0, b3 = 0, b4 = 0, b5 = 0, b6 = 0;
    for (let i = 0; i < len; i++) {
      const w = rand() * 2 - 1;
      b0 = 0.99886 * b0 + w * 0.0555179;
      b1 = 0.99332 * b1 + w * 0.0750759;
      b2 = 0.96900 * b2 + w * 0.1538520;
      b3 = 0.86650 * b3 + w * 0.3104856;
      b4 = 0.55000 * b4 + w * 0.5329522;
      b5 = -0.7616 * b5 - w * 0.0168980;
      data[i] = (b0 + b1 + b2 + b3 + b4 + b5 + b6 + w * 0.5362) * 0.06;
      b6 = w * 0.115926;
    }
  }
  // Crossfade loop ends (50 ms) so looping never clicks.
  const fade = Math.min(Math.floor(ctx.sampleRate * 0.05), len >> 2);
  for (let i = 0; i < fade; i++) {
    const t = i / fade;
    data[i] = data[i] * t + data[len - fade + i] * (1 - t);
  }
  return buf;
}

// Synthesised stereo cathedral impulse response with subtle early reflections and a warm
// high-damped limestone decay tail of `decaySeconds` (RT60).
function makeCathedralImpulse(ctx, decaySeconds) {
  const sr = ctx.sampleRate;
  const len = Math.max(1, Math.floor(sr * Math.min(decaySeconds * 1.15, 5.0)));
  const buf = ctx.createBuffer(2, len, sr);
  const preDelay = Math.floor(sr * 0.018);
  const earlyTaps = [0.026, 0.041, 0.059, 0.083, 0.112];
  for (let ch = 0; ch < 2; ch++) {
    const data = buf.getChannelData(ch);
    const rand = mulberry32(ch === 0 ? 1013 : 2027);
    let lp = 0;
    for (let i = preDelay; i < len; i++) {
      const t = (i - preDelay) / sr;
      // Exponential decay (-60 dB at decaySeconds).
      const env = Math.exp(-6.9078 * (t / decaySeconds));
      // Progressive low-pass damping as the tail decays (stone & air absorption).
      const alpha = Math.max(0.08, 0.55 * Math.exp(-t * 0.9));
      const white = rand() * 2 - 1;
      lp += alpha * (white - lp);
      data[i] = lp * env * 0.65;
    }
    // Add discrete early reflections slightly offset per channel for stereo width.
    earlyTaps.forEach((sec, idx) => {
      const pos = Math.floor((sec + (ch ? 0.004 : 0)) * sr);
      if (pos < len) data[pos] += (0.28 / (idx + 1)) * (idx % 2 === 0 ? 1 : -1);
    });
  }
  return buf;
}

export function createSound(cfg = TUNING.audio) {
  const AudioCtx = typeof window !== "undefined" ? (window.AudioContext || window.webkitAudioContext) : null;
  let ctx = null;
  let enabled = true;
  let started = false;
  let master = null;
  let windGain = null;
  let roomGain = null;
  let cricketGain = null; // night only (setNight)
  let night = false;
  let stepDry = null;
  let stepWet = null;
  let convolver = null;
  let noiseBuf = null;
  let currentDecay = 0;
  let smoothInterior = 0;

  // Period music playlist: streamed via <audio> through a low-pass filter so it sounds muffled
  // outside the church walls and opens into full clarity inside.
  let musicUrls = [];
  let musicIndex = 0;
  let musicEl = null;
  let musicFilter = null;
  let musicGain = null;
  let musicGapTimer = null;
  let trackCb = () => {}; // cb(index of the playing track) when one starts, cb(null) when it stops

  function playCurrentTrack() {
    if (!musicEl || !musicUrls.length || !enabled || !started) return;
    clearTimeout(musicGapTimer);
    musicGapTimer = null;
    const url = musicUrls[musicIndex % musicUrls.length];
    if (musicEl.dataset.src !== url) {
      musicEl.dataset.src = url;
      musicEl.src = url;
    }
    musicEl.play().catch(() => {});
  }

  function setupMusicNodes(now) {
    if (musicEl || typeof Audio === "undefined") return;
    musicEl = new Audio();
    musicEl.preload = "none";
    musicEl.crossOrigin = "anonymous";
    musicEl.addEventListener("playing", () => trackCb(musicIndex % Math.max(musicUrls.length, 1)));
    musicEl.addEventListener("pause", () => trackCb(null));
    musicEl.addEventListener("ended", () => {
      if (!musicUrls.length) return;
      musicIndex = (musicIndex + 1) % musicUrls.length;
      clearTimeout(musicGapTimer);
      musicGapTimer = setTimeout(() => playCurrentTrack(), cfg.musicGapSeconds * 1000);
    });
    const src = ctx.createMediaElementSource(musicEl);
    musicFilter = ctx.createBiquadFilter();
    musicFilter.type = "lowpass";
    musicFilter.frequency.setValueAtTime(cfg.musicFilterOutside, now);
    musicGain = ctx.createGain();
    musicGain.gain.setValueAtTime(cfg.musicGainOutside, now);
    src.connect(musicFilter);
    musicFilter.connect(musicGain);
    musicGain.connect(master);
  }

  function init() {
    if (started || !AudioCtx) return;
    try {
      ctx = new AudioCtx();
    } catch {
      return;
    }
    started = true;
    const now = ctx.currentTime;

    master = ctx.createGain();
    master.gain.setValueAtTime(enabled ? cfg.masterGain : 0, now);
    master.connect(ctx.destination);

    // 1. Exterior breeze: pink noise -> LFO-modulated bandpass -> windGain -> master.
    noiseBuf = makeNoiseBuffer(ctx, 4.0, 42, false);
    const windSrc = ctx.createBufferSource();
    windSrc.buffer = noiseBuf;
    windSrc.loop = true;
    const windFilter = ctx.createBiquadFilter();
    windFilter.type = "bandpass";
    windFilter.frequency.setValueAtTime(cfg.windFreq, now);
    windFilter.Q.setValueAtTime(cfg.windQ, now);
    const lfo = ctx.createOscillator();
    lfo.type = "sine";
    lfo.frequency.setValueAtTime(cfg.windLfoHz, now);
    const lfoGain = ctx.createGain();
    lfoGain.gain.setValueAtTime(cfg.windLfoDepth, now);
    lfo.connect(lfoGain);
    lfoGain.connect(windFilter.frequency);
    windGain = ctx.createGain();
    windGain.gain.setValueAtTime(cfg.windGain, now);
    windSrc.connect(windFilter);
    windFilter.connect(windGain);
    windGain.connect(master);
    windSrc.start(now);
    lfo.start(now);

    // 2. Interior room tone: brown noise -> warm low bandpass -> roomGain -> master.
    const brownBuf = makeNoiseBuffer(ctx, 4.0, 99, true);
    const roomSrc = ctx.createBufferSource();
    roomSrc.buffer = brownBuf;
    roomSrc.loop = true;
    const roomFilter = ctx.createBiquadFilter();
    roomFilter.type = "bandpass";
    roomFilter.frequency.setValueAtTime(cfg.roomFreq, now);
    roomFilter.Q.setValueAtTime(cfg.roomQ, now);
    roomGain = ctx.createGain();
    roomGain.gain.setValueAtTime(0, now);
    roomSrc.connect(roomFilter);
    roomFilter.connect(roomGain);
    roomGain.connect(master);
    roomSrc.start(now);

    // 2b. Night crickets, outside: a 4.3 kHz tone in bursts of fast pulses (cricketPulseHz) that come
    // and go every 1 / cricketChirpHz seconds, two voices slightly apart.
    cricketGain = ctx.createGain();
    cricketGain.gain.setValueAtTime(0, now);
    cricketGain.connect(master);
    for (const [freq, rate, pan] of [[cfg.cricketFreq, cfg.cricketChirpHz, -0.5], [cfg.cricketFreq * 1.07, cfg.cricketChirpHz * 0.83, 0.5]]) {
      const tone = ctx.createOscillator();
      tone.frequency.setValueAtTime(freq, now);
      const pulse = ctx.createGain(); // gain = 0.5 + 0.5 * the pulse oscillator
      pulse.gain.setValueAtTime(0.5, now);
      const pulseOsc = ctx.createOscillator();
      pulseOsc.frequency.setValueAtTime(cfg.cricketPulseHz, now);
      const pulseDepth = ctx.createGain();
      pulseDepth.gain.setValueAtTime(0.5, now);
      pulseOsc.connect(pulseDepth);
      pulseDepth.connect(pulse.gain);
      const chirp = ctx.createGain(); // the burst: on for part of each chirp period
      chirp.gain.setValueAtTime(0.35, now);
      const chirpOsc = ctx.createOscillator();
      chirpOsc.frequency.setValueAtTime(rate, now);
      const chirpDepth = ctx.createGain();
      chirpDepth.gain.setValueAtTime(0.65, now);
      chirpOsc.connect(chirpDepth);
      chirpDepth.connect(chirp.gain);
      tone.connect(pulse);
      pulse.connect(chirp);
      if (ctx.createStereoPanner) {
        const p = ctx.createStereoPanner();
        p.pan.setValueAtTime(pan, now);
        chirp.connect(p);
        p.connect(cricketGain);
      } else chirp.connect(cricketGain);
      tone.start(now);
      pulseOsc.start(now);
      chirpOsc.start(now);
    }

    // 3. Footstep dry + cathedral reverb wet buses.
    stepDry = ctx.createGain();
    stepDry.gain.setValueAtTime(1, now);
    stepDry.connect(master);

    convolver = ctx.createConvolver();
    currentDecay = cfg.reverbMin;
    convolver.buffer = makeCathedralImpulse(ctx, currentDecay);
    stepWet = ctx.createGain();
    stepWet.gain.setValueAtTime(cfg.reverbWetOutside, now);
    stepWet.connect(convolver);
    convolver.connect(master);

    setupMusicNodes(now);
  }

  function unlock() {
    if (!started) init();
    if (ctx && ctx.state === "suspended") ctx.resume().catch(() => {});
    if (enabled && musicUrls.length && musicEl && musicEl.paused && !musicGapTimer) playCurrentTrack();
  }

  function setMusic(urls) {
    musicUrls = Array.isArray(urls) ? urls.filter(Boolean) : [];
    musicIndex = 0;
    if (started && enabled && musicUrls.length) playCurrentTrack();
  }

  function setEnabled(on) {
    enabled = !!on;
    if (master && ctx) {
      master.gain.setTargetAtTime(enabled ? cfg.masterGain : 0, ctx.currentTime, 0.04);
    }
    if (musicEl) {
      if (!enabled) {
        clearTimeout(musicGapTimer);
        musicGapTimer = null;
        musicEl.pause();
      } else if (started && musicUrls.length) {
        playCurrentTrack();
      }
    }
  }

  function playStep({ surface = "gravel", run = false, index = 0 }) {
    if (!enabled || !ctx || ctx.state !== "running") return;
    const now = ctx.currentTime;
    const boost = run ? cfg.stepRunBoost : 1;
    // Alternate slight pitch & stereo offset for natural left/right footsteps.
    const side = index % 2 === 0 ? -1 : 1;
    const jitter = 0.92 + ((index * 37) % 17) / 100; // 0.92..1.08
    const gain = cfg.stepGain * boost;

    const panner = typeof ctx.createStereoPanner === "function" ? ctx.createStereoPanner() : null;
    const out = panner || stepDry;
    if (panner) {
      panner.pan.setValueAtTime(side * 0.07, now);
      panner.connect(stepDry);
      panner.connect(stepWet);
    }

    if (surface === "stone") {
      // Crisp stone sole tap (short high-passed noise burst).
      const src = ctx.createBufferSource();
      src.buffer = noiseBuf;
      const filt = ctx.createBiquadFilter();
      filt.type = "bandpass";
      filt.frequency.setValueAtTime(1650 * jitter, now);
      filt.Q.setValueAtTime(1.8, now);
      const env = ctx.createGain();
      env.gain.setValueAtTime(0.0001, now);
      env.gain.linearRampToValueAtTime(gain * 0.9, now + 0.004);
      env.gain.exponentialRampToValueAtTime(0.0001, now + 0.032);
      src.connect(filt);
      filt.connect(env);
      env.connect(out);
      src.start(now, (index * 0.31) % 3.5, 0.05);

      // Warm stone heel thud (short pitched sine drop).
      const osc = ctx.createOscillator();
      osc.type = "triangle";
      osc.frequency.setValueAtTime(145 * jitter, now);
      osc.frequency.exponentialRampToValueAtTime(52, now + 0.048);
      const oEnv = ctx.createGain();
      oEnv.gain.setValueAtTime(0.0001, now);
      oEnv.gain.linearRampToValueAtTime(gain * 0.55, now + 0.005);
      oEnv.gain.exponentialRampToValueAtTime(0.0001, now + 0.055);
      osc.connect(oEnv);
      oEnv.connect(out);
      osc.start(now);
      osc.stop(now + 0.06);
    } else {
      // Gravel / earth path: softer, slightly longer granular crunch.
      const src = ctx.createBufferSource();
      src.buffer = noiseBuf;
      const filt = ctx.createBiquadFilter();
      filt.type = "bandpass";
      filt.frequency.setValueAtTime(2200 * jitter, now);
      filt.Q.setValueAtTime(1.1, now);
      const env = ctx.createGain();
      env.gain.setValueAtTime(0.0001, now);
      env.gain.linearRampToValueAtTime(gain * 0.65, now + 0.012);
      env.gain.exponentialRampToValueAtTime(0.0001, now + 0.075);
      src.connect(filt);
      filt.connect(env);
      env.connect(out);
      src.start(now, (index * 0.43) % 3.5, 0.09);

      const osc = ctx.createOscillator();
      osc.type = "sine";
      osc.frequency.setValueAtTime(92 * jitter, now);
      osc.frequency.exponentialRampToValueAtTime(42, now + 0.05);
      const oEnv = ctx.createGain();
      oEnv.gain.setValueAtTime(0.0001, now);
      oEnv.gain.linearRampToValueAtTime(gain * 0.25, now + 0.008);
      oEnv.gain.exponentialRampToValueAtTime(0.0001, now + 0.055);
      osc.connect(oEnv);
      oEnv.connect(out);
      osc.start(now);
      osc.stop(now + 0.06);
    }
  }

  function update({ interior = 0, decay = cfg.reverbMin, step = null, dt = 0.016 }) {
    smoothInterior = adapt(smoothInterior, interior, dt, cfg.tau);
    if (!started || !ctx || ctx.state !== "running") return;
    const now = ctx.currentTime;
    const mix = audioMix(smoothInterior, cfg);
    windGain.gain.setTargetAtTime(mix.windGain, now, 0.08);
    roomGain.gain.setTargetAtTime(mix.roomGain, now, 0.08);
    // crickets fall away faster than the wind on the way in (none inside)
    cricketGain.gain.setTargetAtTime(night ? cfg.cricketGain * Math.max(0, 1 - 2 * smoothInterior) : 0, now, 0.15);
    stepWet.gain.setTargetAtTime(mix.reverbWet, now, 0.08);
    if (musicGain && musicFilter) {
      musicGain.gain.setTargetAtTime(mix.musicGain, now, 0.12);
      musicFilter.frequency.setTargetAtTime(mix.musicCutoff, now, 0.12);
    }
    if (convolver && Math.abs(decay - currentDecay) > 0.25) {
      currentDecay = decay;
      convolver.buffer = makeCathedralImpulse(ctx, currentDecay);
    }
    if (step) playStep(step);
  }

  // cb(i): track i of the list given to setMusic is now playing; cb(null): no music is playing
  // (paused, muted, or the gap between tracks).
  function onTrack(cb) { trackCb = typeof cb === "function" ? cb : () => {}; }

  // Night ambience: crickets outside (the light is chosen per visit, sim/light.js).
  function setNight(on) { night = !!on; }

  return { unlock, setMusic, onTrack, setEnabled, setNight, isEnabled: () => enabled, running: () => !!ctx && ctx.state === "running", update };
}
