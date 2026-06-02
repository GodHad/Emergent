import React, { useEffect, useMemo, useRef, useState } from 'react';
import { toast } from 'sonner';
import '@/App.css';
import { Toaster } from '@/components/ui/sonner';
import { SparkleRainCanvas } from '@/components/SparkleRainCanvas';
import { CursorTrail } from '@/components/CursorTrail';
import { BackgroundGradient } from '@/components/BackgroundGradient';
import { SplashScreen } from '@/components/SplashScreen';
import { ChatBubble } from '@/components/ChatBubble';
import { Composer } from '@/components/Composer';
import { DateSeparator } from '@/components/DateSeparator';
import { http } from '@/lib/api';
import { getDeviceId } from '@/lib/deviceId';
import { whichDateChanged } from '@/lib/formatTimes';
import {
  clearBadge,
  registerServiceWorker,
  isPushSupported,
  isStandalonePWA,
  subscribeForPush,
} from '@/lib/pushNotifications';
import { CHAT } from '@/constants/testIds';
import {
  isSoundEnabled as readSoundEnabled,
  setSoundEnabled as writeSoundEnabled,
  playReceived,
  playTranslation,
} from '@/lib/sounds';

const POSTS_CACHE_KEY = 'danya-rachel-posts-cache-v1';

function readCachedPosts() {
  try {
    const raw = localStorage.getItem(POSTS_CACHE_KEY);
    if (!raw) return null;
    const parsed = JSON.parse(raw);
    return Array.isArray(parsed) ? parsed : null;
  } catch (_e) {
    return null;
  }
}

function writeCachedPosts(posts) {
  try {
    localStorage.setItem(POSTS_CACHE_KEY, JSON.stringify(posts));
  } catch (_e) {
    /* quota or disabled storage — ignore */
  }
}

function useDeviceId() {
  const [id] = useState(() => getDeviceId());
  return id;
}

const IDENTITY_STORAGE_KEY = 'chat_identity_v1';

function readIdentity() {
  if (typeof window === 'undefined') return null;
  try {
    const v = window.localStorage.getItem(IDENTITY_STORAGE_KEY);
    return v === 'danya' || v === 'rachel' ? v : null;
  } catch (_e) {
    return null;
  }
}

function writeIdentity(name) {
  if (typeof window === 'undefined') return;
  try {
    window.localStorage.setItem(IDENTITY_STORAGE_KEY, name);
  } catch (_e) {
    /* no-op */
  }
}

function computeGlowingIds(posts) {
  // Glow the newest contiguous run (ending at the last post) from same device_id.
  if (!posts || posts.length === 0) return new Set();
  const last = posts[posts.length - 1];
  const targetDevice = last.device_id;
  const ids = new Set();
  for (let i = posts.length - 1; i >= 0; i -= 1) {
    if (posts[i].device_id === targetDevice) {
      ids.add(posts[i].id);
    } else {
      break;
    }
  }
  return ids;
}

function Home() {
  // Lazy-init from localStorage so the feed shows INSTANTLY on every launch,
  // long before the first network fetch resolves.
  const [posts, setPosts] = useState(() => readCachedPosts() || []);
  const [loading, setLoading] = useState(() => readCachedPosts() === null);
  const deviceId = useDeviceId();
  const feedEndRef = useRef(null);
  const scrolledByUserRef = useRef(false);
  // Tracks whether the per-session "cinematic scroll" intro animation
  // (snap-to-top → smooth fast-forward to bottom) has already played.
  // It is intentionally NOT persisted — every fresh PWA launch replays it.
  const cinematicPlayedRef = useRef(false);

  // Notification permission state — drives whether we show the small
  // "enable notifications" pill below the title. Once it transitions to
  // 'granted' or 'denied', the button hides forever and the layout is
  // back to the original look.
  const [notifPermission, setNotifPermission] = useState(() => {
    if (typeof window === 'undefined' || typeof Notification === 'undefined') {
      return 'unsupported';
    }
    return Notification.permission || 'default';
  });
  const [notifBusy, setNotifBusy] = useState(false);

  // Identity pick — "danya" or "rachel". Once chosen, the picker disappears
  // forever (persisted in localStorage). The chosen name is sent up with
  // every POST /api/posts and becomes the bold first line of every push
  // notification the OTHER device receives.
  const [identity, setIdentity] = useState(() => readIdentity());
  const showIdentityPicker =
    identity == null && typeof window !== 'undefined';

  const onPickIdentity = (name) => {
    writeIdentity(name);
    setIdentity(name);
  };

  // Sound on/off — controls whether the airy electric-piano + sparkly
  // fairy-dust voices fire on send / receive / translation events.
  // Default OFF; user opts in via the title-bar pill.
  const [soundOn, setSoundOn] = useState(() => readSoundEnabled());
  const toggleSound = () => {
    const next = !soundOn;
    writeSoundEnabled(next);
    setSoundOn(next);
  };

  // iOS PWA notification-banner contract (best-effort):
  //   The bold "app-name" line iOS auto-prefixes onto every Web Push
  //   notification comes from the active manifest's `name`. The user
  //   wants that line to read as the SENDER's name on each recipient's
  //   phone — i.e. if I'm rachel, the banner header on every push I
  //   receive should say "danya", because danya is the only person who
  //   can send me messages. Vice versa on danya's phone.
  //
  //   We solve this by serving two static manifest files
  //   (`/manifest-as-rachel.json` and `/manifest-as-danya.json`), each
  //   with `name` set to the OPPOSITE identity. As soon as the user
  //   picks (or we recall their pick on app boot), we swap the
  //   <link rel="manifest"> href to the matching one.
  //
  //   We INTENTIONALLY do NOT touch the apple-mobile-web-app-title
  //   meta tag here — it stays at the product name "danya & rachel" so
  //   the Add-to-Home-Screen install dialog and the home-screen icon
  //   label both remain branded. iOS sources the install dialog title
  //   from apple-mobile-web-app-title (preferred) while sourcing the
  //   notification app-name from manifest.name; this split is what lets
  //   us have both a branded install flow AND a per-identity banner.
  //
  //   CAVEAT: iOS bakes the manifest values into the home-screen
  //   shortcut at "Add to Home Screen" time and aggressively caches
  //   them. For an already-installed PWA, picking a different identity
  //   (or picking one for the first time after this code ships) WILL
  //   NOT change the existing banner header — the user must REMOVE the
  //   PWA from the home screen and re-add it after picking their
  //   identity.
  useEffect(() => {
    if (typeof document === 'undefined') return;
    if (identity !== 'danya' && identity !== 'rachel') return;
    const manifestHref =
      identity === 'rachel' ? '/manifest-as-rachel.json' : '/manifest-as-danya.json';

    // Swap the <link rel="manifest"> if present, or create one.
    let manifestLink = document.querySelector('link[rel="manifest"]');
    if (!manifestLink) {
      manifestLink = document.createElement('link');
      manifestLink.rel = 'manifest';
      document.head.appendChild(manifestLink);
    }
    if (manifestLink.getAttribute('href') !== manifestHref) {
      manifestLink.setAttribute('href', manifestHref);
    }
    // Note: apple-mobile-web-app-title is deliberately NOT swapped here.
    // It stays at the static branded value "danya & rachel" defined in
    // index.html so iOS keeps the install dialog title + home-screen
    // icon label branded.
  }, [identity]);

  // The pill should only appear inside the installed iOS PWA (standalone
  // mode) when push is supported and permission is still 'default'.
  const showNotifBtn =
    typeof window !== 'undefined' &&
    notifPermission === 'default' &&
    isPushSupported() &&
    isStandalonePWA();

  const onEnableNotifications = async () => {
    if (notifBusy) return;
    setNotifBusy(true);
    let ok = false;
    let errMessage = null;
    try {
      // Force a fresh subscription on every explicit user tap. This wipes
      // any old subscription tied to a stale VAPID key (which would keep
      // returning HTTP 400 from Apple forever) and creates a brand-new
      // one signed against the backend's CURRENT key. The user has the
      // pill in front of them — re-binding is exactly what they want.
      ok = await subscribeForPush(deviceId, { force: true });
    } catch (e) {
      errMessage = e?.message || String(e);
    } finally {
      const finalPerm =
        typeof Notification !== 'undefined' ? Notification.permission || 'default' : 'unsupported';
      setNotifPermission(finalPerm);
      setNotifBusy(false);
    }

    if (ok) {
      // Fire a real test push and report what Apple/Mozilla/Google said.
      // Pass the user's chosen identity so the backend can build a test
      // banner that MIRRORS the real banner (i.e. title = the OPPOSITE
      // person's name, body = "1 new message"). That way the very first
      // notification a user sees confirms the exact 2-line layout they'll
      // get from real posts.
      const identityQS = identity ? `?as_identity=${encodeURIComponent(identity)}` : '';
      let attempt = 0;
      let testData = null;
      while (attempt < 2) {
        attempt += 1;
        try {
          const r = await fetch(
            `${process.env.REACT_APP_BACKEND_URL}/api/push/test/${encodeURIComponent(deviceId)}${identityQS}`,
            { method: 'POST' },
          );
          testData = await r.json().catch(() => ({}));
          if (testData.ok) break;
          // If APS rejected with 400/410, the subscription is dead — force
          // a fresh resubscribe and try ONE more time.
          if ([400, 410].includes(testData.status) && attempt === 1) {
            try {
              await subscribeForPush(deviceId, { force: true });
            } catch (_e) {
              break;
            }
            continue;
          }
          break;
        } catch (e) {
          testData = { ok: false, error: e?.message || String(e) };
          break;
        }
      }
      if (testData?.ok) {
        toast.success('notifications enabled 🖤 — test sent', { duration: 8000 });
      } else {
        const detail = testData?.error || 'unknown error';
        const status = testData?.status ? ` (HTTP ${testData.status})` : '';
        toast.error(`subscribed, but test push failed${status}: ${detail}`, {
          duration: 15000,
        });
      }
    } else if (typeof Notification !== 'undefined' && Notification.permission === 'denied') {
      toast.error('notifications blocked — enable in iOS Settings → Notifications', {
        duration: 12000,
      });
    } else if (errMessage) {
      toast.error(`couldn't enable notifications: ${errMessage}`, { duration: 12000 });
    } else {
      toast('notifications not enabled — try tapping again', { duration: 8000 });
    }
  };

  useEffect(() => {
    // iOS PWA viewport-fix.
    //
    // ONLY runs inside the installed PWA (standalone mode) — never on the
    // regular browser/website version.  Performs ONE clean scroll-and-back
    // per viewport-change event (initial load + keyboard show/hide), which
    // is just enough to force iOS to repaint the safe-area-inset-bottom
    // region without firing repeated scrolls that would interrupt the user.
    const isStandalone =
      window.matchMedia?.('(display-mode: standalone)').matches ||
      window.navigator?.standalone === true;
    if (!isStandalone) return undefined;

    // Quiet 80 px of slack at the bottom so the programmatic scroll always
    // has somewhere to go (invisible to the user, hidden under the composer).
    const prevMinHeight = document.body.style.minHeight;
    document.body.style.minHeight = `calc(100vh + 80px)`;

    const nudge = () => {
      try {
        window.scrollTo(0, 60);
        requestAnimationFrame(() => {
          window.scrollTo(0, 0);
        });
      } catch (_e) {
        /* no-op */
      }
    };

    // ONE scroll shortly after first paint.
    const initialTimer = setTimeout(nudge, 300);

    // ONE scroll after each viewport change (keyboard show/hide, rotation),
    // debounced so it fires exactly once per event.
    let resizeTimer = null;
    const onViewportChange = () => {
      clearTimeout(resizeTimer);
      resizeTimer = setTimeout(nudge, 250);
    };

    if (window.visualViewport) {
      window.visualViewport.addEventListener('resize', onViewportChange);
    } else {
      window.addEventListener('resize', onViewportChange);
    }

    return () => {
      clearTimeout(initialTimer);
      clearTimeout(resizeTimer);
      if (window.visualViewport) {
        window.visualViewport.removeEventListener('resize', onViewportChange);
      } else {
        window.removeEventListener('resize', onViewportChange);
      }
      document.body.style.minHeight = prevMinHeight;
    };
  }, []);

  // Lift the composer above the iOS keyboard when it appears.
  //
  // Strategy: track the MAXIMUM visualViewport height we've ever seen as
  // our "screen height" baseline. The difference between that baseline and
  // the current visualViewport height ≈ keyboard height. This is more
  // reliable than `window.innerHeight - visualViewport.height` which on
  // iOS PWA standalone often reports 0 (because the layout viewport also
  // shrinks when the keyboard is up).
  useEffect(() => {
    if (typeof window === 'undefined' || !window.visualViewport) return undefined;

    const root = document.documentElement;
    const vv = window.visualViewport;
    let maxHeight = vv.height;

    const update = () => {
      // Whenever we see a TALLER visual viewport, that's a new max (i.e.
      // the keyboard just collapsed and we now know the real screen size).
      if (vv.height > maxHeight) maxHeight = vv.height;
      const kb = Math.max(0, Math.round(maxHeight - vv.height));
      // Treat anything under 80 px as noise (system bars / safe areas).
      root.style.setProperty('--kb-offset', `${kb > 80 ? kb : 0}px`);
    };

    update();
    vv.addEventListener('resize', update);
    // Intentionally NOT listening to vv.scroll — on iOS PWA standalone the
    // visualViewport reports tiny scroll fluctuations during normal page
    // scrolling (a few px of overscroll springiness). That was causing
    // `--kb-offset` to wobble on every scroll tick, which combined with
    // the `transition: bottom 220ms` on .composer-wrap meant the composer
    // visibly bounced around as the user scrolled the feed.
    // Also re-evaluate when an input gains/loses focus so we don't wait
    // for the resize event (which can lag the keyboard animation slightly).
    const onFocusEvent = () => {
      // Defer one frame so the visualViewport reports its updated height.
      requestAnimationFrame(() => {
        setTimeout(update, 50);
        setTimeout(update, 250);
        setTimeout(update, 500);
      });
    };
    document.addEventListener('focusin', onFocusEvent, true);
    document.addEventListener('focusout', onFocusEvent, true);

    return () => {
      vv.removeEventListener('resize', update);
      document.removeEventListener('focusin', onFocusEvent, true);
      document.removeEventListener('focusout', onFocusEvent, true);
      root.style.setProperty('--kb-offset', '0px');
    };
  }, []);

  // Live-measure the composer-wrap height so the chat feed's bottom
  // padding can be exactly `--gap-feed` taller than the composer —
  // making the gap between the newest post and the composer visually
  // identical to the gap between any two adjacent posts. Reacts to:
  //   • initial layout
  //   • attachment strip appearing / disappearing
  //   • audio recording UI expanding the composer
  //   • multi-line text growing the input box
  //   • safe-area-inset changes (e.g. orientation flip)
  useEffect(() => {
    if (typeof window === 'undefined' || typeof ResizeObserver === 'undefined') {
      return undefined;
    }
    const composer = document.querySelector('.composer-wrap');
    if (!composer) return undefined;
    const root = document.documentElement;
    const update = () => {
      const h = composer.getBoundingClientRect().height;
      // Round to whole pixels to avoid sub-pixel jitter in the feed
      // bottom-padding on every resize tick.
      root.style.setProperty('--composer-h', `${Math.round(h)}px`);
    };
    update();
    const ro = new ResizeObserver(update);
    ro.observe(composer);
    window.addEventListener('orientationchange', update);
    return () => {
      ro.disconnect();
      window.removeEventListener('orientationchange', update);
    };
  }, []);

  // Register the service worker on mount and clear any pending badge.
  // The SW handles incoming push notifications and OS badge updates.
  // Also auto-requests notification permission on the user's first gesture
  // (iOS only allows permission prompts during a real user-initiated event).
  useEffect(() => {
    if (typeof window === 'undefined') return undefined;
    registerServiceWorker().catch(() => {});

    const syncPermission = () => {
      if (typeof Notification !== 'undefined') {
        setNotifPermission(Notification.permission || 'default');
      }
    };

    // Whenever the app becomes visible (open from background or tab switch),
    // clear the unread badge for this device AND re-sync notification
    // permission state so the pill hides if the user enabled it via iOS
    // Settings while the app was backgrounded.
    const onVisible = () => {
      if (document.visibilityState === 'visible') {
        clearBadge(deviceId).catch(() => {});
        syncPermission();
      }
    };
    onVisible();
    document.addEventListener('visibilitychange', onVisible);

    // SILENT path: if the user already granted permission in a previous
    // session but the backend never received a working subscription (e.g.
    // because of the historical VAPID bug), re-subscribe silently on
    // launch. No iOS sheet is shown because permission is already granted.
    // This guarantees a fresh subscription record is uploaded every PWA
    // launch when push is already allowed.
    if (
      isPushSupported() &&
      isStandalonePWA() &&
      typeof Notification !== 'undefined' &&
      Notification.permission === 'granted'
    ) {
      subscribeForPush(deviceId).catch(() => {});
    }

    // GESTURE path: if permission is still 'default', wait for the very
    // first user interaction (iOS requires a real gesture to show the
    // permission sheet) and then trigger the native iOS "Allow
    // Notifications?" prompt. This is a safety net for users who never
    // tap the explicit "enable notifications" pill below the title.
    let firstGestureHandler = null;
    const gestureEvents = ['touchstart', 'click', 'pointerdown', 'keydown'];
    if (
      isPushSupported() &&
      isStandalonePWA() &&
      typeof Notification !== 'undefined' &&
      Notification.permission === 'default'
    ) {
      firstGestureHandler = () => {
        gestureEvents.forEach((evt) =>
          document.removeEventListener(evt, firstGestureHandler),
        );
        subscribeForPush(deviceId)
          .catch(() => {})
          .finally(syncPermission);
      };
      gestureEvents.forEach((evt) =>
        document.addEventListener(evt, firstGestureHandler, { passive: true, once: true }),
      );
    }

    return () => {
      document.removeEventListener('visibilitychange', onVisible);
      if (firstGestureHandler) {
        gestureEvents.forEach((evt) =>
          document.removeEventListener(evt, firstGestureHandler),
        );
      }
    };
  }, [deviceId]);

  // Ref pointing at the most-recent `load` function. Used by the SW
  // message listener (further below) to trigger an instant refetch when
  // a push arrives — instead of waiting for the next 8s poll tick.
  const loadRef = useRef(null);

  useEffect(() => {
    let mounted = true;
    let firstLoadDone = false;
    // Counter for consecutive "this poll returned fewer posts than I have
    // cached" responses. After two of these in a row (~16s), we trust the
    // backend and let the cache shrink — this lets genuine wipes propagate
    // without sacrificing protection against transient network blips.
    let suspiciousShrinkCount = 0;
    async function load() {
      try {
        const resp = await http.get('/posts');
        if (!mounted) return;
        const fresh = resp.data || [];
        const cached = readCachedPosts() || [];

        // Defensive merge: if the new response is SHORTER than the cache,
        // be suspicious — most likely cause is a transient network/backend
        // hiccup that we shouldn't propagate to the UI.  After 2 consecutive
        // such responses though, trust it (real wipes, real deletions).
        if (fresh.length < cached.length && cached.length > 0) {
          suspiciousShrinkCount += 1;
          if (suspiciousShrinkCount < 2) {
            // Show cached posts the first time we encounter this.
            if (posts.length === 0) setPosts(cached);
            firstLoadDone = true;
            return;
          }
          // Two consecutive shrinks — accept the backend's truth.
        } else {
          suspiciousShrinkCount = 0;
        }

        setPosts(fresh);
        writeCachedPosts(fresh);
        firstLoadDone = true;
      } catch (_e) {
        // Network/HTTP error: fall back to the cache if we haven't shown
        // anything yet, otherwise leave the existing in-memory posts alone.
        if (mounted && !firstLoadDone) {
          const cached = readCachedPosts() || [];
          setPosts(cached);
        }
      } finally {
        if (mounted) setLoading(false);
      }
    }
    loadRef.current = load;
    load();
    // Light polling for cross-device updates (no websockets in v1).
    const t = setInterval(load, 8000);
    return () => {
      mounted = false;
      clearInterval(t);
      loadRef.current = null;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  // Listen for `push-received` messages from the service worker. The SW
  // sends these for EVERY incoming push, including ones whose visible
  // banner it suppressed because the app is currently focused. Triggering
  // an instant feed refresh makes the new post pop in immediately rather
  // than after the next 8s poll — so the chat feels real-time even when
  // the OS banner is hidden.
  useEffect(() => {
    if (typeof navigator === 'undefined' || !('serviceWorker' in navigator)) {
      return undefined;
    }
    const onSwMessage = (event) => {
      const data = event && event.data;
      if (!data || typeof data !== 'object') return;
      if (data.type === 'push-received') {
        // Fire-and-forget; loadRef will be null only briefly during HMR.
        try {
          loadRef.current && loadRef.current();
        } catch (_e) {
          /* no-op */
        }
      }
    };
    navigator.serviceWorker.addEventListener('message', onSwMessage);
    return () => {
      navigator.serviceWorker.removeEventListener('message', onSwMessage);
    };
  }, []);

  // Reusable "fast scroll to bottom" — 250 ms ease-out cubic on window.scrollY.
  // Used both for the initial cinematic intro AND every time THIS device
  // sends a new message. Returns a cleanup function the effect can call.
  const fastScrollToBottom = (allowCancel = true) => {
    const sc = document.scrollingElement || document.documentElement;
    const startY = window.scrollY || sc.scrollTop || 0;
    const targetY = Math.max(0, sc.scrollHeight - sc.clientHeight);
    const distance = targetY - startY;
    if (distance <= 0) return () => {};

    const duration = 250;
    const t0 = performance.now();
    let cancelled = false;

    const cancel = () => {
      cancelled = true;
    };
    if (allowCancel) {
      window.addEventListener('touchstart', cancel, { passive: true, once: true });
      window.addEventListener('wheel', cancel, { passive: true, once: true });
    }

    const step = (now) => {
      if (cancelled) return;
      const elapsed = now - t0;
      const t = Math.min(1, elapsed / duration);
      const eased = 1 - Math.pow(1 - t, 3);
      window.scrollTo(0, startY + distance * eased);
      if (t < 1) {
        requestAnimationFrame(step);
      } else if (allowCancel) {
        window.removeEventListener('touchstart', cancel);
        window.removeEventListener('wheel', cancel);
      }
    };
    requestAnimationFrame(step);

    return () => {
      cancel();
      if (allowCancel) {
        window.removeEventListener('touchstart', cancel);
        window.removeEventListener('wheel', cancel);
      }
    };
  };

  // Helper: is the user currently within `tolerance` px of the bottom?
  // Used both for the "other side just posted" auto-scroll rule and the
  // "own post just got its translation populated" rule.
  const isNearBottom = (tolerance = 200) => {
    const sc = document.scrollingElement || document.documentElement;
    return sc.scrollHeight - sc.scrollTop - sc.clientHeight < tolerance;
  };

  useEffect(() => {
    // Scroll behavior on post-list LENGTH changes.
    //
    //   • First non-empty render this session → cinematic intro
    //     (snap to top → fast scroll to bottom).
    //   • Self-send (last post's device_id matches this device) →
    //     always fast-scroll to the bottom.
    //   • Other-side post → only auto-scroll if the user is near the
    //     bottom already; if they're up reading older messages, leave
    //     them where they are.
    if (!feedEndRef.current) return undefined;
    if (posts.length === 0) return undefined;

    if (!cinematicPlayedRef.current) {
      cinematicPlayedRef.current = true;
      scrolledByUserRef.current = false;
      window.scrollTo(0, 0);
      const startTimer = setTimeout(() => {
        fastScrollToBottom(true);
      }, 100);
      return () => clearTimeout(startTimer);
    }

    const newest = posts[posts.length - 1];
    if (newest && newest.device_id === deviceId) {
      // Tiny delay so the new bubble has actually been laid out before
      // we measure scrollHeight; without this the target can be stale.
      const t = setTimeout(() => fastScrollToBottom(false), 30);
      return () => clearTimeout(t);
    }
    if (newest && newest.device_id !== deviceId) {
      // Other-side post just arrived (either via polling or via the
      // SW push-received nudge). Fire the receive sound — piano +
      // sparkly swoosh overlaid in the same key. No-op when sound is
      // toggled off in localStorage.
      playReceived();
    }
    if (newest && isNearBottom(200)) {
      // Other-side post + user already at the bottom — keep glued.
      const t = setTimeout(() => fastScrollToBottom(false), 30);
      return () => clearTimeout(t);
    }
    return undefined;
  }, [posts.length, deviceId]);

  // SEPARATE effect: detect when ANY post's translation populates
  // asynchronously (typically ~2–3 s after the post is created). When
  // that happens the bubble grows downward — if it grew past the visible
  // area the new translation ends up hidden behind the composer / off
  // the bottom of the screen. Re-scroll if the user is still near the
  // bottom. We skip the very first run so we don't auto-scroll on the
  // cached posts that were already translated long ago.
  //
  // This intentionally tracks BOTH own and counterpart posts: previously
  // we filtered to `device_id === deviceId` (own-only), which meant the
  // sender saw their bubble auto-snap once the LLM translation arrived
  // but the recipient's view never re-scrolled when the same translation
  // landed on the counterpart's bubble. Both sides need the same
  // behavior — when a translation pops in and the user is glued to the
  // bottom, keep them glued.
  const allTranslationsRef = useRef(null);
  useEffect(() => {
    const snapshot = {};
    for (const p of posts) {
      snapshot[p.id] = !!(p.translation && p.translation.trim());
    }
    const prev = allTranslationsRef.current;
    allTranslationsRef.current = snapshot;

    if (prev == null) return; // first run — just record state, don't scroll.

    let justTranslated = false;
    for (const id of Object.keys(snapshot)) {
      if (snapshot[id] && !prev[id]) {
        justTranslated = true;
        break;
      }
    }
    if (justTranslated) {
      // Translation just popped in — fire the lighter "piano only"
      // sound (no swoosh, a slightly higher pitch to differentiate
      // it from a fresh post). No-op when sound is toggled off.
      playTranslation();
    }
    if (justTranslated && cinematicPlayedRef.current && isNearBottom(220)) {
      // Defer a couple frames so the bubble has been re-laid out at its
      // new (taller) height before we measure scrollHeight.
      const t = setTimeout(() => fastScrollToBottom(false), 60);
      return () => clearTimeout(t);
    }
    return undefined;
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [posts, deviceId]);

  useEffect(() => {
    function onScroll() {
      scrolledByUserRef.current = true;
    }
    window.addEventListener('wheel', onScroll, { passive: true });
    window.addEventListener('touchmove', onScroll, { passive: true });
    return () => {
      window.removeEventListener('wheel', onScroll);
      window.removeEventListener('touchmove', onScroll);
    };
  }, []);

  const glowing = useMemo(() => computeGlowingIds(posts), [posts]);

  const handleSent = (newPost) => {
    setPosts((prev) => {
      // dedupe by id
      if (prev.some((p) => p.id === newPost.id)) return prev;
      const next = [...prev, newPost];
      writeCachedPosts(next);
      return next;
    });
    scrolledByUserRef.current = false;
  };

  return (
    <div className="app-shell" data-testid={CHAT.page}>
      <SplashScreen />
      <BackgroundGradient />
      <SparkleRainCanvas />
      <CursorTrail />
      <div className="app-page">
        <h1 className="app-title" data-testid={CHAT.title}>
          danya 🖤 rachel
        </h1>
        {showIdentityPicker && (
          <div className="identity-picker" data-testid="identity-picker">
            <div className="identity-picker__heading">select one:</div>
            <div className="identity-picker__divider" aria-hidden="true" />
            <div className="identity-picker__row">
              <button
                type="button"
                className="identity-btn identity-btn--danya"
                onClick={() => onPickIdentity('danya')}
                data-testid="identity-btn-danya"
              >
                danya
              </button>
              <button
                type="button"
                className="identity-btn identity-btn--rachel"
                onClick={() => onPickIdentity('rachel')}
                data-testid="identity-btn-rachel"
              >
                rachel
              </button>
            </div>
          </div>
        )}
        {showNotifBtn && (
          <button
            type="button"
            className="notif-btn"
            onClick={onEnableNotifications}
            disabled={notifBusy}
            data-testid="enable-notifications-btn"
            aria-label="enable notifications"
          >
            <span aria-hidden="true">🔔</span>
            <span>{notifBusy ? 'enabling…' : 'enable notifications'}</span>
          </button>
        )}
        <button
          type="button"
          className={`notif-btn sound-toggle-btn ${soundOn ? 'is-on' : 'is-off'}`}
          onClick={toggleSound}
          data-testid="sound-toggle-btn"
          aria-label={soundOn ? 'turn sound off' : 'turn sound on'}
          aria-pressed={soundOn}
        >
          <span aria-hidden="true">{soundOn ? '🔊' : '🔇'}</span>
          <span>{soundOn ? 'sound on' : 'sound off'}</span>
        </button>
        <ul className="chat-feed" data-testid={CHAT.feed}>
          {loading && posts.length === 0 && (
            <li className="empty-state" data-testid={CHAT.emptyState}>
              loading…
            </li>
          )}
          {!loading && posts.length === 0 && (
            <li className="empty-state" data-testid={CHAT.emptyState}>
              no posts yet — start the conversation 🖤
            </li>
          )}
          {posts.map((p, idx) => {
            const prev = idx > 0 ? posts[idx - 1] : null;
            const dateChange = prev ? whichDateChanged(prev, p) : 'first';
            return (
              <React.Fragment key={p.id}>
                {dateChange && (
                  <DateSeparator post={p} changedAt={dateChange} />
                )}
                <ChatBubble
                  post={p}
                  isMine={p.device_id === deviceId}
                  isGlowing={glowing.has(p.id)}
                />
              </React.Fragment>
            );
          })}
          <li ref={feedEndRef} aria-hidden="true" />
        </ul>
      </div>
      <Composer onSent={handleSent} deviceId={deviceId} identity={identity} />
      <Toaster richColors position="top-center" />
    </div>
  );
}

function App() {
  return <Home />;
}

export default App;
