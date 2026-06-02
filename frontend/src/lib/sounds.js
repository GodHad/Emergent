// SoundManager — UI feedback sounds for the "my love" PWA.
//
// Two voices, both tuned to high G (G6 ≈ 1568 Hz):
//
//   1. XYLOPHONE (ding)
//      • Bright wooden mallet timbre — fundamental sine + inharmonic 4th
//        partial (~3.93×) for the characteristic xylophone "ping".
//      • Sharp transient, fast exponential decay over ~0.45 s.
//      • Played on SEND, RECEIVE, and TRANSLATION events.
//
//   2. SPARKLY FAIRY DUST (shimmer)
//      • Multiple sine sparkles tuned to G major harmonics (G6, B6, D7,
//        G7) that twinkle in and out at staggered times across ~2.5 s.
//      • Layered with a gently rising bandpass-filtered noise shimmer.
//      • Played on SEND and RECEIVE only (overlaid on top of the
//        xylophone so the two voices ring together in the same key).
//
// IMPORTANT iOS contract:
//   We render each voice into an OfflineAudioContext → AudioBuffer →
//   16-bit PCM WAV blob, then play through HTMLAudioElement. This is
//   the only way to make iOS respect the physical ring/silent switch:
//   Web Audio API output plays REGARDLESS of the silent switch (because
//   iOS treats it as Solo Ambient / Playback session), whereas an
//   <audio> element honours the user's mute preference automatically.
//
// User-gesture rule:
//   iOS requires every HTMLAudioElement to be played at least once
//   inside a user gesture before it can be played from a passive
//   context (polling, push-received message, translation arrival).
//   `primeAudioOnFirstGesture()` installs a once-only document-level
//   listener that silently primes both elements on the very first tap
//   anywhere in the app.

// Reference frequency: G6 = high G, the user's chosen key.
const G6 = 1567.98;

let xyloAudio = null;
let sparkleAudio = null;
let initPromise = null;
let primedListenerInstalled = false;

// ---------- WAV encoding ----------
//
// Standard 16-bit PCM mono WAV. About 30 lines including header math.
const audioBufferToWavBlob = (buffer) => {
  const numChannels = 1; // we always render mono
  const sampleRate = buffer.sampleRate;
  const samples = buffer.getChannelData(0);
  const bytesPerSample = 2;
  const blockAlign = numChannels * bytesPerSample;
  const byteRate = sampleRate * blockAlign;
  const dataSize = samples.length * bytesPerSample;
  const bufferSize = 44 + dataSize;

  const ab = new ArrayBuffer(bufferSize);
  const view = new DataView(ab);

  const writeString = (offset, str) => {
    for (let i = 0; i < str.length; i += 1) {
      view.setUint8(offset + i, str.charCodeAt(i));
    }
  };

  writeString(0, 'RIFF');
  view.setUint32(4, 36 + dataSize, true);
  writeString(8, 'WAVE');
  writeString(12, 'fmt ');
  view.setUint32(16, 16, true); // PCM chunk size
  view.setUint16(20, 1, true); // PCM format
  view.setUint16(22, numChannels, true);
  view.setUint32(24, sampleRate, true);
  view.setUint32(28, byteRate, true);
  view.setUint16(32, blockAlign, true);
  view.setUint16(34, 16, true); // bits per sample
  writeString(36, 'data');
  view.setUint32(40, dataSize, true);

  // Convert float [-1, 1] → int16, with simple clipping.
  let offset = 44;
  for (let i = 0; i < samples.length; i += 1) {
    const s = Math.max(-1, Math.min(1, samples[i]));
    view.setInt16(offset, s < 0 ? s * 0x8000 : s * 0x7fff, true);
    offset += 2;
  }

  return new Blob([view], { type: 'audio/wav' });
};

// ---------- Voice: xylophone ----------
const renderXylophone = async (fundamental = G6, duration = 0.45) => {
  const sampleRate = 44100;
  const length = Math.floor(sampleRate * (duration + 0.05));
  const ctx = new (window.OfflineAudioContext || window.webkitOfflineAudioContext)(
    1,
    length,
    sampleRate,
  );

  const t0 = 0;

  // --- Partial 1: the fundamental — soft sine for the body of the tone.
  const osc1 = ctx.createOscillator();
  osc1.type = 'sine';
  osc1.frequency.value = fundamental;
  const g1 = ctx.createGain();
  g1.gain.setValueAtTime(0.0001, t0);
  g1.gain.exponentialRampToValueAtTime(0.65, t0 + 0.002);
  g1.gain.exponentialRampToValueAtTime(0.001, t0 + duration);
  osc1.connect(g1);
  g1.connect(ctx.destination);
  osc1.start(t0);
  osc1.stop(t0 + duration + 0.02);

  // --- Partial 2: ~3.93× inharmonic — this is what gives xylophones
  //                their distinctive "wooden ping" attack.
  const osc2 = ctx.createOscillator();
  osc2.type = 'sine';
  osc2.frequency.value = fundamental * 3.93;
  const g2 = ctx.createGain();
  g2.gain.setValueAtTime(0.0001, t0);
  g2.gain.exponentialRampToValueAtTime(0.5, t0 + 0.001);
  // The wooden partial decays MUCH faster than the fundamental, leaving
  // a clean sine tail behind.
  g2.gain.exponentialRampToValueAtTime(0.001, t0 + 0.18);
  osc2.connect(g2);
  g2.connect(ctx.destination);
  osc2.start(t0);
  osc2.stop(t0 + duration + 0.02);

  // --- Partial 3: ~9.5× very high inharmonic — adds the bright
  //                "click" right at the moment of strike. Very short.
  const osc3 = ctx.createOscillator();
  osc3.type = 'sine';
  osc3.frequency.value = fundamental * 9.5;
  const g3 = ctx.createGain();
  g3.gain.setValueAtTime(0.0001, t0);
  g3.gain.exponentialRampToValueAtTime(0.18, t0 + 0.0008);
  g3.gain.exponentialRampToValueAtTime(0.001, t0 + 0.05);
  osc3.connect(g3);
  g3.connect(ctx.destination);
  osc3.start(t0);
  osc3.stop(t0 + duration + 0.02);

  return ctx.startRendering();
};

// ---------- Voice: sparkly fairy dust ----------
const renderFairy = async (fundamental = G6, duration = 2.5) => {
  const sampleRate = 44100;
  const length = Math.floor(sampleRate * (duration + 0.1));
  const ctx = new (window.OfflineAudioContext || window.webkitOfflineAudioContext)(
    1,
    length,
    sampleRate,
  );

  const t0 = 0;

  // --- Background shimmer: bandpass-filtered noise.
  // Generate pink-ish noise into a buffer source.
  const noiseLength = Math.floor(sampleRate * duration);
  const noiseBuf = ctx.createBuffer(1, noiseLength, sampleRate);
  const nd = noiseBuf.getChannelData(0);
  let b0 = 0;
  let b1 = 0;
  let b2 = 0;
  for (let i = 0; i < noiseLength; i += 1) {
    const white = Math.random() * 2 - 1;
    b0 = 0.99765 * b0 + white * 0.099046;
    b1 = 0.963 * b1 + white * 0.2965164;
    b2 = 0.57 * b2 + white * 1.0526913;
    nd[i] = (b0 + b1 + b2 + white * 0.1848) * 0.18;
  }
  const noiseSrc = ctx.createBufferSource();
  noiseSrc.buffer = noiseBuf;

  const bp = ctx.createBiquadFilter();
  bp.type = 'bandpass';
  bp.Q.value = 8; // resonant — gives a sweet glittery character
  // Sweep upward across the duration: starts low (one octave below) and
  // rises to one octave above, then settles back to the fundamental.
  bp.frequency.setValueAtTime(fundamental * 0.5, t0);
  bp.frequency.exponentialRampToValueAtTime(fundamental * 2, t0 + duration * 0.65);
  bp.frequency.exponentialRampToValueAtTime(fundamental, t0 + duration);

  const noiseGain = ctx.createGain();
  noiseGain.gain.setValueAtTime(0.0001, t0);
  noiseGain.gain.exponentialRampToValueAtTime(0.18, t0 + 0.25);
  noiseGain.gain.exponentialRampToValueAtTime(0.08, t0 + duration * 0.65);
  noiseGain.gain.exponentialRampToValueAtTime(0.001, t0 + duration);

  noiseSrc.connect(bp);
  bp.connect(noiseGain);
  noiseGain.connect(ctx.destination);
  noiseSrc.start(t0);
  noiseSrc.stop(t0 + duration + 0.05);

  // --- G-major sparkle voices (root, major 3rd, perfect 5th, octave).
  // Each enters and exits at a different point so the sparkles twinkle
  // rather than drone. Intervals chosen to stay diatonic in G major.
  const sparkleHarmonics = [
    fundamental, // G6
    fundamental * 1.25, // ≈ B6  (major third)
    fundamental * 1.5, // ≈ D7  (perfect fifth)
    fundamental * 2, // G7  (octave above)
    fundamental * 2.5, // ≈ B7
    fundamental * 3, // ≈ D8
  ];
  sparkleHarmonics.forEach((freq, idx) => {
    const osc = ctx.createOscillator();
    osc.type = 'sine';
    osc.frequency.value = freq;

    const g = ctx.createGain();
    // Stagger the sparkle entry/exit so they twinkle. Earlier harmonics
    // shimmer first; higher ones come in later for a "rising fairy"
    // sense of motion.
    const startOffset = 0.04 + idx * 0.32;
    const peakAt = startOffset + 0.12;
    const fadeAt = startOffset + 0.55 + Math.random() * 0.2;
    g.gain.setValueAtTime(0.0001, t0);
    g.gain.setValueAtTime(0.0001, t0 + startOffset);
    g.gain.exponentialRampToValueAtTime(0.1, t0 + peakAt);
    g.gain.exponentialRampToValueAtTime(0.001, t0 + Math.min(fadeAt, duration));

    osc.connect(g);
    g.connect(ctx.destination);
    osc.start(t0);
    osc.stop(t0 + duration + 0.05);
  });

  return ctx.startRendering();
};

// ---------- Public API ----------

// Lazy / idempotent initialiser. The OfflineAudioContext rendering happens
// once per page-load; afterwards we keep the WAV blob URLs around and just
// reset audio.currentTime + .play() on each trigger. Total bake time is
// usually < 100 ms on modern phones.
const ensureReady = () => {
  if (initPromise) return initPromise;
  initPromise = (async () => {
    try {
      if (typeof window === 'undefined') return;
      const xyloBuf = await renderXylophone(G6, 0.45);
      const sparkleBuf = await renderFairy(G6, 2.5);

      const xyloBlob = audioBufferToWavBlob(xyloBuf);
      const sparkleBlob = audioBufferToWavBlob(sparkleBuf);

      xyloAudio = new Audio(URL.createObjectURL(xyloBlob));
      xyloAudio.preload = 'auto';
      // Slightly lower volume so the doubled-up xylophone + sparkle on
      // send / receive never feels harsh.
      xyloAudio.volume = 0.75;

      sparkleAudio = new Audio(URL.createObjectURL(sparkleBlob));
      sparkleAudio.preload = 'auto';
      sparkleAudio.volume = 0.6;
    } catch (_e) {
      // Audio synthesis is best-effort — never let a sound failure
      // crash the rest of the app.
      xyloAudio = null;
      sparkleAudio = null;
    }
  })();
  return initPromise;
};

// Prime BOTH audio elements during a user gesture so they can later be
// triggered from passive contexts (polling, push-received). Plays each
// element at volume 0 for one frame then pauses — invisible to the user,
// satisfies iOS's "must be played in a gesture once" rule.
//
// Safe to call multiple times — only installs its listener once and
// only runs the priming once.
export const primeAudioOnFirstGesture = () => {
  if (primedListenerInstalled) return;
  if (typeof document === 'undefined') return;
  primedListenerInstalled = true;

  const onFirstTap = async () => {
    try {
      await ensureReady();
      if (!xyloAudio || !sparkleAudio) return;
      const realXyloVol = xyloAudio.volume;
      const realSparkleVol = sparkleAudio.volume;
      try {
        xyloAudio.volume = 0;
        sparkleAudio.volume = 0;
        await xyloAudio.play();
        await sparkleAudio.play();
        xyloAudio.pause();
        sparkleAudio.pause();
        xyloAudio.currentTime = 0;
        sparkleAudio.currentTime = 0;
      } finally {
        xyloAudio.volume = realXyloVol;
        sparkleAudio.volume = realSparkleVol;
      }
    } catch (_e) {
      /* iOS might still reject — fail silent and rely on a real send/click. */
    }
  };

  // capture:true so we beat any stopPropagation handlers further down.
  document.addEventListener('click', onFirstTap, { once: true, capture: true });
  document.addEventListener('touchend', onFirstTap, { once: true, capture: true });
};

const triggerXylo = async () => {
  await ensureReady();
  if (!xyloAudio) return;
  try {
    xyloAudio.currentTime = 0;
    await xyloAudio.play();
  } catch (_e) {
    /* Browser blocked playback (iOS silent switch / no prior gesture). */
  }
};

const triggerSparkle = async () => {
  await ensureReady();
  if (!sparkleAudio) return;
  try {
    sparkleAudio.currentTime = 0;
    await sparkleAudio.play();
  } catch (_e) {
    /* see triggerXylo */
  }
};

export const playSent = () => {
  // Fire both voices simultaneously — xylophone ping overlaid with the
  // 2.5 s fairy-dust shimmer in the same key.
  triggerXylo();
  triggerSparkle();
};

export const playReceived = () => {
  triggerXylo();
  triggerSparkle();
};

export const playTranslation = () => {
  // Translation = just the xylophone ping. The user explicitly wanted
  // the swoosh confined to send + receive so the translation event
  // sounds lighter and shorter.
  triggerXylo();
};
