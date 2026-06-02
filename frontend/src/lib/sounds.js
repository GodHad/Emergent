// SoundManager — high, light, airy UI feedback sounds synthesized entirely
// with the Web Audio API. No external .mp3 / .wav assets are needed; this
// keeps the PWA bundle small and lets us guarantee the exact musical key
// across send / receive / translation events.
//
// Two voices, both tuned in the same high key (E major-ish around E6/G#6/B6
// so it sits comfortably above speech but never harsh):
//
//   1. PIANO (ding)
//      • Bell-ish FM electric-piano voice (sine carrier modulated by a
//        higher sine).
//      • Short attack, ~0.45 s decay with a hint of stereo width.
//      • Used on send, receive, and translation-arrived events.
//
//   2. SWOOSH (fairy-dust shimmer)
//      • Bandpass-filtered pink noise that rises in centre frequency over
//        ~2.5 s, layered with three random high sine "sparkles" that
//        twinkle in and out.
//      • Long graceful tail.
//      • Used ONLY on send + receive (overlaid on top of the piano so the
//        two voices ring together in the same key).
//
// Honour an explicit user toggle: only plays when `isSoundEnabled()` is
// true. Lazily creates a single AudioContext on first call so iOS's
// "audio context must be created after user gesture" rule is satisfied
// naturally — the first call always happens inside an onClick / sent
// handler.

const SOUND_PREF_KEY = 'soundEnabled';

// All voices play around this fundamental. E6 ≈ 1318.5 Hz — high, light,
// and bright. Pick a frequency that sounds airy rather than piercing.
const FUNDAMENTAL_HZ = 1318.51;

let audioCtx = null;
let masterGain = null;

const getAudioCtx = () => {
  if (typeof window === 'undefined') return null;
  if (audioCtx) return audioCtx;
  const Ctor = window.AudioContext || window.webkitAudioContext;
  if (!Ctor) return null;
  try {
    audioCtx = new Ctor();
    masterGain = audioCtx.createGain();
    // Cap overall volume so the layered voices never feel loud or harsh.
    masterGain.gain.value = 0.42;
    masterGain.connect(audioCtx.destination);
  } catch (_e) {
    audioCtx = null;
    masterGain = null;
  }
  return audioCtx;
};

const resumeIfSuspended = async () => {
  const ctx = getAudioCtx();
  if (!ctx) return null;
  if (ctx.state === 'suspended') {
    try {
      await ctx.resume();
    } catch (_e) {
      /* iOS sometimes rejects resume outside a user gesture — fail silent */
    }
  }
  return ctx;
};

export const isSoundEnabled = () => {
  if (typeof window === 'undefined') return false;
  try {
    return window.localStorage.getItem(SOUND_PREF_KEY) === '1';
  } catch (_e) {
    return false;
  }
};

export const setSoundEnabled = (on) => {
  if (typeof window === 'undefined') return;
  try {
    window.localStorage.setItem(SOUND_PREF_KEY, on ? '1' : '0');
  } catch (_e) {
    /* no-op */
  }
  // Eagerly create the audio context so the very NEXT trigger plays
  // without a one-tap-warmup gap (the click that toggled this counts as
  // the required user gesture).
  if (on) getAudioCtx();
};

// ---------- Voice: electric piano "ding" ----------
//
// FM synthesis: a sine carrier at FUNDAMENTAL_HZ modulated by a sine
// modulator at 2× the fundamental. The modulator's amplitude is enveloped
// downward so the timbre starts bell-like and quickly mellows into a
// soft electric-piano tail.
const playPianoVoice = (ctx, startAt, fundamental = FUNDAMENTAL_HZ) => {
  const t0 = startAt;
  const dur = 0.45; // ~0.5 s total — user spec

  // Modulator (gives the "bell-y / electric piano" colour).
  const modulator = ctx.createOscillator();
  modulator.type = 'sine';
  modulator.frequency.value = fundamental * 2;

  const modGain = ctx.createGain();
  // Modulation depth envelope: starts strong (bell-like attack), fades to
  // nothing so the sustain is pure sine (mellow tail).
  modGain.gain.setValueAtTime(fundamental * 1.8, t0);
  modGain.gain.exponentialRampToValueAtTime(0.001, t0 + 0.12);
  modulator.connect(modGain);

  // Carrier — its frequency is fundamental + modulator's signal.
  const carrier = ctx.createOscillator();
  carrier.type = 'sine';
  carrier.frequency.value = fundamental;
  modGain.connect(carrier.frequency);

  // Amplitude envelope — fast attack (~5 ms), gentle exponential decay.
  const ampEnv = ctx.createGain();
  ampEnv.gain.setValueAtTime(0.0001, t0);
  ampEnv.gain.exponentialRampToValueAtTime(0.9, t0 + 0.005);
  ampEnv.gain.exponentialRampToValueAtTime(0.001, t0 + dur);
  carrier.connect(ampEnv);

  // Subtle highpass at ~600 Hz to remove any low rumble and keep the
  // voice feeling light and airy.
  const hp = ctx.createBiquadFilter();
  hp.type = 'highpass';
  hp.frequency.value = 600;
  ampEnv.connect(hp);

  hp.connect(masterGain);

  modulator.start(t0);
  modulator.stop(t0 + dur + 0.05);
  carrier.start(t0);
  carrier.stop(t0 + dur + 0.05);
};

// ---------- Voice: fairy-dust sparkly swoosh ----------
//
// Bandpass-filtered pink noise whose centre frequency sweeps upward (think
// of glitter falling, getting brighter) + three short sine "sparkles" at
// random pitches that twinkle in and out of the same key. ~2.5 s total.
const buildNoiseBuffer = (ctx, durationSec) => {
  const sampleRate = ctx.sampleRate;
  const frames = Math.floor(sampleRate * durationSec);
  const buf = ctx.createBuffer(1, frames, sampleRate);
  const data = buf.getChannelData(0);
  // Pink-ish noise via simple Voss-McCartney-ish filter on white noise.
  let b0 = 0;
  let b1 = 0;
  let b2 = 0;
  for (let i = 0; i < frames; i += 1) {
    const white = Math.random() * 2 - 1;
    b0 = 0.99765 * b0 + white * 0.099046;
    b1 = 0.963 * b1 + white * 0.2965164;
    b2 = 0.57 * b2 + white * 1.0526913;
    data[i] = (b0 + b1 + b2 + white * 0.1848) * 0.18;
  }
  return buf;
};

const playSwooshVoice = (ctx, startAt, fundamental = FUNDAMENTAL_HZ) => {
  const t0 = startAt;
  const dur = 2.5; // ~2.5 s total — user spec

  // --- Filtered pink-noise body ---
  const noiseBuffer = buildNoiseBuffer(ctx, dur + 0.1);
  const noiseSrc = ctx.createBufferSource();
  noiseSrc.buffer = noiseBuffer;

  const bandpass = ctx.createBiquadFilter();
  bandpass.type = 'bandpass';
  bandpass.Q.value = 6; // moderately resonant → glittery, not roar
  // Sweep the centre frequency upward across the duration. Start two
  // octaves below the fundamental for a "rising shimmer" feel, end one
  // octave above.
  bandpass.frequency.setValueAtTime(fundamental * 0.5, t0);
  bandpass.frequency.exponentialRampToValueAtTime(fundamental * 2.5, t0 + dur * 0.75);
  bandpass.frequency.exponentialRampToValueAtTime(fundamental * 1.6, t0 + dur);

  const noiseGain = ctx.createGain();
  // Soft attack and a long graceful tail.
  noiseGain.gain.setValueAtTime(0.0001, t0);
  noiseGain.gain.exponentialRampToValueAtTime(0.28, t0 + 0.18);
  noiseGain.gain.exponentialRampToValueAtTime(0.12, t0 + dur * 0.55);
  noiseGain.gain.exponentialRampToValueAtTime(0.001, t0 + dur);

  noiseSrc.connect(bandpass);
  bandpass.connect(noiseGain);
  noiseGain.connect(masterGain);
  noiseSrc.start(t0);
  noiseSrc.stop(t0 + dur + 0.05);

  // --- Three sparkle sines layered on top ---
  // Tuned to musically-related intervals above the fundamental so they
  // stay in the same key: root, major third, perfect fifth (×2 octave).
  const sparkleHarmonics = [
    fundamental * 2, // octave above the piano fundamental
    fundamental * 2.5, // major third above that (musically supportive)
    fundamental * 3, // perfect fifth — adds a magical "twinkle"
  ];
  sparkleHarmonics.forEach((freq, idx) => {
    const osc = ctx.createOscillator();
    osc.type = 'sine';
    osc.frequency.value = freq;

    const g = ctx.createGain();
    // Stagger sparkle entry & exit so they twinkle rather than drone.
    const startOffset = 0.08 + idx * 0.35;
    const peakAt = startOffset + 0.15;
    const fadeAt = startOffset + 0.6;
    g.gain.setValueAtTime(0.0001, t0);
    g.gain.setValueAtTime(0.0001, t0 + startOffset);
    g.gain.exponentialRampToValueAtTime(0.12, t0 + peakAt);
    g.gain.exponentialRampToValueAtTime(0.001, t0 + fadeAt);

    osc.connect(g);
    g.connect(masterGain);
    osc.start(t0);
    osc.stop(t0 + dur + 0.05);
  });
};

// ---------- Public triggers ----------
//
// Each trigger respects the sound-enabled preference. Send + receive
// overlay the piano and the swoosh so they ring together; translation
// plays only the piano (the user wanted that distinction).

export const playSent = async () => {
  if (!isSoundEnabled()) return;
  const ctx = await resumeIfSuspended();
  if (!ctx) return;
  const t0 = ctx.currentTime + 0.005;
  try {
    playPianoVoice(ctx, t0);
    playSwooshVoice(ctx, t0);
  } catch (_e) {
    /* no-op */
  }
};

export const playReceived = async () => {
  if (!isSoundEnabled()) return;
  const ctx = await resumeIfSuspended();
  if (!ctx) return;
  const t0 = ctx.currentTime + 0.005;
  try {
    playPianoVoice(ctx, t0);
    playSwooshVoice(ctx, t0);
  } catch (_e) {
    /* no-op */
  }
};

export const playTranslation = async () => {
  if (!isSoundEnabled()) return;
  const ctx = await resumeIfSuspended();
  if (!ctx) return;
  const t0 = ctx.currentTime + 0.005;
  try {
    // Translation = just the piano ding (no swoosh). A slightly higher
    // pitch helps the ear distinguish it from a fresh-post event.
    playPianoVoice(ctx, t0, FUNDAMENTAL_HZ * 1.25); // ≈ G#6
  } catch (_e) {
    /* no-op */
  }
};
