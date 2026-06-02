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
//   2. GLITTER (twinkly bursts)
//      • ~28 individual short sine "twinkles" scattered across the
//        duration, each at a high G-major pitch (root, 3rd, 5th in
//        octaves G6–D8). Each twinkle has a sharp attack and a
//        ~80–180 ms exponential decay so they read as discrete
//        sparkles rather than a sustained shimmer.
//      • A faint high-shelf filtered noise floor underneath ties the
//        twinkles together into a single "glitter" voice.
//      • ~2.0 s total.
//      • Played on SEND and RECEIVE only (overlaid on top of the
//        xylophone so both voices ring together in the same key).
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
let glitterAudio = null;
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

// ---------- Voice: glitter (discrete twinkly bursts) ----------
//
// Distinct from the old "fairy dust shimmer": this voice is ~28 separate
// short sine pulses at high-G-major pitches, scattered across the duration
// with random timing. Each pulse has a fast attack and short decay so the
// ear hears them as individual sparkles (the "tinkle of glitter falling"
// feel) rather than a continuous wash.
const renderGlitter = async (fundamental = G6, duration = 2.0) => {
  const sampleRate = 44100;
  const length = Math.floor(sampleRate * (duration + 0.2));
  const ctx = new (window.OfflineAudioContext || window.webkitOfflineAudioContext)(
    1,
    length,
    sampleRate,
  );

  // G-major-friendly multipliers up two octaves above the fundamental.
  // Stays diatonic so the voice sits in the same key as the xylophone.
  //   G6, B6, D7, G7, B7, D8, G8
  const harmonicMultipliers = [1, 1.25, 1.5, 2, 2.5, 3, 4];

  // ~28 discrete twinkles. Each is a deterministic sine burst with a
  // random pitch (from the harmonic set), random start time, and a
  // randomised short decay so the texture feels organic.
  const twinkleCount = 28;
  for (let i = 0; i < twinkleCount; i += 1) {
    // Slight bias toward earlier in the duration so the glitter starts
    // strong and tapers gracefully (matches the user's "glitter falling"
    // mental model).
    const tStart =
      (Math.random() * 0.55 + Math.random() * 0.45) * duration * 0.92;
    const mult =
      harmonicMultipliers[Math.floor(Math.random() * harmonicMultipliers.length)];
    const freq = fundamental * mult;

    const osc = ctx.createOscillator();
    osc.type = 'sine';
    osc.frequency.value = freq;

    const g = ctx.createGain();
    // Random peak amplitude between 0.08 and 0.18 so each twinkle has a
    // slightly different loudness. Sharp attack (~3 ms), short decay
    // (80–180 ms).
    const peakAmp = 0.08 + Math.random() * 0.1;
    const decay = 0.08 + Math.random() * 0.1;
    g.gain.setValueAtTime(0.00001, tStart);
    g.gain.exponentialRampToValueAtTime(peakAmp, tStart + 0.003);
    g.gain.exponentialRampToValueAtTime(0.0001, tStart + decay);

    osc.connect(g);
    g.connect(ctx.destination);
    osc.start(tStart);
    osc.stop(tStart + decay + 0.05);
  }

  // Very faint high-shelf noise floor underneath the twinkles — gives
  // them a unifying glittery sparkle without sounding washed-out.
  const noiseLen = Math.floor(sampleRate * duration);
  const noiseBuf = ctx.createBuffer(1, noiseLen, sampleRate);
  const nd = noiseBuf.getChannelData(0);
  for (let i = 0; i < noiseLen; i += 1) {
    nd[i] = (Math.random() * 2 - 1) * 0.04;
  }
  const noiseSrc = ctx.createBufferSource();
  noiseSrc.buffer = noiseBuf;

  const hp = ctx.createBiquadFilter();
  hp.type = 'highpass';
  hp.frequency.value = fundamental * 4; // only super-high frequencies
  hp.Q.value = 0.7;

  const noiseGain = ctx.createGain();
  // Gentle fade-in/out so the noise floor never asserts itself, just
  // adds a "glitter shimmer" undercurrent.
  noiseGain.gain.setValueAtTime(0.0001, 0);
  noiseGain.gain.exponentialRampToValueAtTime(0.06, 0.15);
  noiseGain.gain.exponentialRampToValueAtTime(0.0001, duration);

  noiseSrc.connect(hp);
  hp.connect(noiseGain);
  noiseGain.connect(ctx.destination);
  noiseSrc.start(0);
  noiseSrc.stop(duration + 0.05);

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
      // 2.0 seconds — user spec. Slightly shorter than the previous
      // 2.5 s fairy voice so the glitter doesn't overstay its welcome.
      const glitterBuf = await renderGlitter(G6, 2.0);

      const xyloBlob = audioBufferToWavBlob(xyloBuf);
      const glitterBlob = audioBufferToWavBlob(glitterBuf);

      xyloAudio = new Audio(URL.createObjectURL(xyloBlob));
      xyloAudio.preload = 'auto';
      // Slightly lower volume so the doubled-up xylophone + glitter on
      // send / receive never feels harsh.
      xyloAudio.volume = 0.75;

      glitterAudio = new Audio(URL.createObjectURL(glitterBlob));
      glitterAudio.preload = 'auto';
      glitterAudio.volume = 0.6;
    } catch (_e) {
      // Audio synthesis is best-effort — never let a sound failure
      // crash the rest of the app.
      xyloAudio = null;
      glitterAudio = null;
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
      if (!xyloAudio || !glitterAudio) return;
      const realXyloVol = xyloAudio.volume;
      const realGlitterVol = glitterAudio.volume;
      try {
        xyloAudio.volume = 0;
        glitterAudio.volume = 0;
        await xyloAudio.play();
        await glitterAudio.play();
        xyloAudio.pause();
        glitterAudio.pause();
        xyloAudio.currentTime = 0;
        glitterAudio.currentTime = 0;
      } finally {
        xyloAudio.volume = realXyloVol;
        glitterAudio.volume = realGlitterVol;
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

const triggerGlitter = async () => {
  await ensureReady();
  if (!glitterAudio) return;
  try {
    glitterAudio.currentTime = 0;
    await glitterAudio.play();
  } catch (_e) {
    /* see triggerXylo */
  }
};

export const playSent = () => {
  // Fire both voices simultaneously — xylophone ping overlaid with the
  // 2.0 s glitter shimmer in the same key.
  triggerXylo();
  triggerGlitter();
};

export const playReceived = () => {
  triggerXylo();
  triggerGlitter();
};

export const playTranslation = () => {
  // Translation = just the xylophone ping. The user explicitly wanted
  // the glitter confined to send + receive so the translation event
  // sounds lighter and shorter.
  triggerXylo();
};
