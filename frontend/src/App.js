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
  playReceived,
  playTranslation,
  primeAudioOnFirstGesture,
} from '@/lib/sounds';
import { useTimeOfDayTheme } from '@/lib/theme';
import { useStableViewportHeight } from '@/lib/useStableViewportHeight';
import { isLiteMode, shouldSkipCanvases } from '@/lib/perfMode';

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
  // Two independent perf flags — see /app/frontend/src/lib/perfMode.js.
  //   liteMode: explicit `?lite=1` → adds CSS overrides (also implies
  //             skipCanvases). Used by automated smoke tests.
  //   skipCanvases: any headless UA OR liteMode → don't mount the
  //             expensive 60fps canvases. Lets me debug VISUAL issues
  //             in Playwright with the production background stack
  //             intact, since real Chromium without GPU acceleration
  //             OOM-crashes on the sparkle + cursor canvases.
  const [liteMode] = useState(() => isLiteMode());
  const [skipCanvases] = useState(() => shouldSkipCanvases());
  useEffect(() => {
    if (liteMode && typeof document !== 'undefined') {
      document.documentElement.classList.add('lite-mode');
    }
    return undefined;
  }, [liteMode]);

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

  // Identity picker has been entirely removed — posts are anonymous and
  // bubble alignment (left vs right) is decided by device_id only. The
  // app's display name is always "my love" everywhere it appears (install
  // dialog, home-screen icon, push-notification banner). See
  // /app/frontend/public/manifest.json and /app/frontend/public/index.html
  // for the canonical sources of that name.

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
      // The banner mirrors a real-post layout (title = "my love", body =
      // "notifications enabled") so users see the exact format they'll
      // get for genuine posts.
      let attempt = 0;
      let testData = null;
      while (attempt < 2) {
        attempt += 1;
        try {
          const r = await fetch(
            `${process.env.REACT_APP_BACKEND_URL}/api/push/test/${encodeURIComponent(deviceId)}`,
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

  // Prime the audio pipeline on the very first user gesture anywhere
  // inside the document. This is required by iOS: HTMLAudioElement.play()
  // can only run for the first time inside a user-gesture handler. After
  // a single primed play, subsequent triggers (including passive ones
  // like "post received via polling" or "translation arrived") will
  // play normally. The helper installs a once-only document listener
  // and is safe to call repeatedly — duplicates are deduped internally.
  useEffect(() => {
    primeAudioOnFirstGesture();
    return undefined;
  }, []);

  useEffect(() => {
    // iOS PWA composer-drift fix — STRONG variant.
    //
    // ONLY runs inside the installed PWA (standalone mode).
    //
    // ROOT CAUSE: iOS Safari auto-scrolls the page up when an input
    // is focused, to keep the focused element visible above the
    // keyboard. Two things go wrong from that on this app:
    //   1. `position: fixed` elements get DRAGGED with the scroll
    //      on iOS Safari (the long-standing iOS fixed-drift bug),
    //      so the composer drifts up into the middle / top of the
    //      visible viewport instead of staying flush above the
    //      keyboard.
    //   2. Even with `body.overflow-y: hidden` (the lighter lock I
    //      tried in the previous iteration), iOS STILL performs the
    //      synthetic scroll for input focus — overflow: hidden only
    //      blocks USER scrolling, not iOS's programmatic focus
    //      scroll. The lock then traps the page in the scrolled-up
    //      state, hiding the title off-screen.
    //
    // Scroll-lock during composer input focus.
    //
    // Previously this used the "Bootstrap modal" pattern (`position: fixed`
    // on body + `top: -scrollY`) to prevent iOS from dragging the page
    // around when the keyboard opens. That pattern is no longer needed:
    // the document itself is now non-scrollable (html / body have
    // `overflow: hidden` set permanently in CSS — see index.css), and
    // scroll has been moved into `.app-shell`. So we just lock the
    // shell's overflow during composer focus to prevent iOS from
    // auto-scrolling the shell to bring the input into view (which
    // could otherwise momentarily yank the title or feed off-screen).
    const isStandalone =
      window.matchMedia?.('(display-mode: standalone)').matches ||
      window.navigator?.standalone === true;
    if (!isStandalone) return undefined;

    const isComposerInput = (el) => {
      if (!el || el.nodeType !== 1) return false;
      let n = el;
      while (n && n !== document.body) {
        if (n.classList?.contains('composer-wrap')) return true;
        n = n.parentNode;
      }
      return false;
    };

    const saved = {
      overflow: '',
      scrollTop: 0,
      locked: false,
    };

    const lock = () => {
      if (saved.locked) return;
      const sc = document.querySelector('.app-shell');
      if (!sc) return;
      saved.scrollTop = sc.scrollTop;
      saved.overflow = sc.style.overflow;
      sc.style.overflow = 'hidden';
      saved.locked = true;
    };

    const unlock = () => {
      if (!saved.locked) return;
      const sc = document.querySelector('.app-shell');
      if (!sc) return;
      sc.style.overflow = saved.overflow;
      // Restore the user's exact scroll position in case iOS managed to
      // scroll the shell anyway between focusin and our lock taking effect.
      sc.scrollTop = saved.scrollTop;
      saved.locked = false;
    };

    const onFocusIn = (e) => {
      if (isComposerInput(e.target)) lock();
    };
    const onFocusOut = (e) => {
      if (isComposerInput(e.target)) unlock();
    };

    document.addEventListener('focusin', onFocusIn, true);
    document.addEventListener('focusout', onFocusOut, true);

    return () => {
      document.removeEventListener('focusin', onFocusIn, true);
      document.removeEventListener('focusout', onFocusOut, true);
      unlock();
    };
  }, []);

  // Lift the composer above the iOS keyboard when it appears.
  //
  // Strategy: track the MAXIMUM visualViewport height we've ever seen as
  // our "screen height" baseline. The difference between that baseline and
  // the current visualViewport height ≈ keyboard height.
  //
  // IMPORTANT iOS quirk: on iOS PWA STANDALONE mode, iOS positions
  // `position: fixed` elements relative to the visualViewport (i.e., above
  // the keyboard automatically), so adding an extra kb-offset lift DOUBLES
  // the offset and pushes the composer to the upper-middle of the screen.
  // In browser Safari (non-PWA), iOS positions fixed against the layout
  // viewport (behind the keyboard), so kb-offset = keyboard height is
  // required. We branch on `isStandalone`.
  useEffect(() => {
    if (typeof window === 'undefined' || !window.visualViewport) return undefined;

    const root = document.documentElement;
    const vv = window.visualViewport;
    let maxHeight = vv.height;
    let wasKbOpen = false;

    const isStandalone =
      window.matchMedia?.('(display-mode: standalone)').matches ||
      window.navigator?.standalone === true;

    const update = () => {
      // Whenever we see a TALLER visual viewport, that's a new max (i.e.
      // the keyboard just collapsed and we now know the real screen size).
      if (vv.height > maxHeight) maxHeight = vv.height;
      const kb = Math.max(0, Math.round(maxHeight - vv.height));
      const isKbOpen = kb > 80;
      // Treat anything under 80 px as noise (system bars / safe areas).

      // kb-offset = how much to lift composer ABOVE the layout-viewport
      // bottom. In standalone PWA we set it to 0 because iOS already
      // positions fixed elements above the keyboard via visualViewport.
      const liftPx = isStandalone ? 0 : (isKbOpen ? kb : 0);
      root.style.setProperty('--kb-offset', `${liftPx}px`);

      // While the keyboard is up, iOS often KEEPS reporting
      // env(safe-area-inset-bottom) at the full home-indicator value
      // (~34 px on iPhones with a home indicator) — even though the
      // home-indicator area is no longer visible because the keyboard
      // is covering it. That phantom 34 px of bottom padding on
      // .composer-wrap is what users perceive as the "white bar"
      // between the composer pill and the top of the keyboard.
      //
      // Collapse the bottom padding to 0 px when the keyboard is open
      // so the composer pill sits flush against the keyboard's top
      // edge. When the keyboard closes, revert to the real safe-area
      // inset so the pill still clears the home indicator.
      root.style.setProperty(
        '--composer-bottom-pad',
        isKbOpen ? '0px' : 'max(env(safe-area-inset-bottom), 12px)',
      );

      // No keyboard-close nudge here — earlier experiments (rounds 12 & 13)
      // tried to programmatically scroll-nudge iOS after keyboard close to
      // clear the bottom white-bar artifact. Those nudges ended up causing
      // a visible flicker (re-entrancy via visualViewport resize events
      // emitted during the scrollTo itself). The proper one-time safe-area
      // repaint already happens on initial app mount via SplashScreen.js's
      // scroll-nudge — that's the fix the user explicitly remembered.
      wasKbOpen = isKbOpen;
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
    // Helper: does the given DOM node belong to the composer pill?
    // Used by the pointerdown re-anchor handler so we only fire on
    // composer-targeted taps, not random page taps.
    const isComposerInputTarget = (el) => {
      if (!el || el.nodeType !== 1) return false;
      let n = el;
      while (n && n !== document.body) {
        if (n.classList?.contains('composer-wrap')) return true;
        n = n.parentNode;
      }
      return false;
    };

    // The re-anchor kick: applies an invisible sub-pixel transform to
    // the composer-wrap for one frame. Composer-wrap has NO `transform`
    // transition (only `bottom` and `padding-bottom`) so this is
    // visually a no-op — but iOS Safari treats it as a layout mutation
    // on a fixed-position element and is forced to recompute its anchor
    // against the current visualViewport.
    const reAnchorKick = () => {
      const wrap = document.querySelector('.composer-wrap');
      if (!wrap) return;
      /* eslint-disable-next-line no-unused-expressions */
      wrap.offsetHeight;
      wrap.style.transform = 'translate3d(0, 0, 0.0001px)';
      requestAnimationFrame(() => {
        requestAnimationFrame(() => {
          wrap.style.transform = '';
        });
      });
    };

    const onFocusEvent = (e) => {
      // Defer one frame so the visualViewport reports its updated height.
      requestAnimationFrame(() => {
        setTimeout(update, 50);
        setTimeout(update, 250);
        setTimeout(update, 500);
      });

      // iOS PWA standalone bug workaround: when the on-screen keyboard
      // appears, iOS Safari is SUPPOSED to re-anchor every
      // `position: fixed` element (the composer-wrap) to the new
      // visualViewport bottom (= keyboard top). Most of the time it
      // does. But occasionally iOS caches the element's pre-keyboard
      // screen position and the composer ends up HIDDEN behind the
      // keyboard until the user taps off and taps back.
      // Schedule the kick at THREE checkpoints during iOS's ~280 ms
      // keyboard slide-up animation so we catch whichever frame iOS
      // would otherwise have cached stale.
      if (e.type === 'focusin' && isStandalone) {
        setTimeout(reAnchorKick, 30);
        setTimeout(reAnchorKick, 180);
        setTimeout(reAnchorKick, 350);

        // DEFENSIVE FALLBACK (user reported: "random open close,
        // sometimes textbox not there and hiding, flickers up a second
        // after"):
        // run a per-frame measurement loop for ~900 ms after focusin.
        // Each frame, measure composer-wrap's actual screen position
        // vs the keyboard top. If composer is BELOW the keyboard top
        // by MORE than ~80 px (i.e., iOS definitively failed to
        // auto-lift), assign `--kb-offset = kb` (the full keyboard
        // height) so composer-wrap.bottom = layout-viewport-bottom - kb
        // = keyboard top.
        //
        // We use a DIRECT ASSIGNMENT (not cumulative add) because the
        // CSS transition on `composer-wrap.bottom` lags 220 ms behind
        // the variable change — a cumulative add would over-lift on
        // every frame during the animation.
        //
        // The 80 px threshold matches the `kb > 80` open-detection
        // noise floor; it's small enough to catch real failures, big
        // enough to ignore transition-lag noise where the composer is
        // halfway between positions.
        const ensureAboveKeyboard = () => {
          const wrap = document.querySelector('.composer-wrap');
          if (!wrap) return;
          const kb = Math.max(0, Math.round(maxHeight - vv.height));
          if (kb <= 80) return;  // keyboard not really open

          const wrapRect = wrap.getBoundingClientRect();
          const kbTop = (vv.height || 0) + (vv.offsetTop || 0);
          const gap = wrapRect.bottom - kbTop;

          if (gap > 80) {
            // iOS auto-lift failed. Manually lift by keyboard height.
            root.style.setProperty('--kb-offset', `${kb}px`);
          }
          // gap <= 80 → composer is at / near keyboard top (auto-lift
          // worked, or our manual lift is mid-transition). No action.
        };
        // 60 fps loop, terminate after 900 ms.
        const stopAt = performance.now() + 900;
        const loop = () => {
          if (performance.now() > stopAt) return;
          ensureAboveKeyboard();
          requestAnimationFrame(loop);
        };
        requestAnimationFrame(loop);
      }

      // SYMMETRIC fallback on focusout: when keyboard closes, if iOS
      // didn't fully reset its auto-lift, the composer can stay
      // "hovering" mid-screen. Force `--kb-offset` back to 0 so the
      // composer drops to the natural bottom.
      if (e.type === 'focusout' && isStandalone) {
        setTimeout(() => {
          const kb = Math.max(0, Math.round(maxHeight - vv.height));
          if (kb <= 80) {
            root.style.setProperty('--kb-offset', '0px');
          }
        }, 300);
      }
    };

    // EARLIER re-anchor on pointerdown — fires BEFORE focusin AND
    // before iOS starts the keyboard animation. Catches the case where
    // a user taps an input but iOS has cached a stale composer-wrap
    // position so badly that even the focusin-time nudge is too late
    // (user reported: "keyboard pops up without the text box above it,
    // and I have to open and close sometimes a few times").
    // We fire ONLY when the pointerdown target is the composer input;
    // other taps on the page don't need this work.
    const onPointerDown = (e) => {
      if (!isStandalone) return;
      if (!isComposerInputTarget(e.target)) return;
      // Kick immediately, then again 16 ms / 100 ms later — covering
      // the brief window before iOS begins the keyboard animation.
      reAnchorKick();
      setTimeout(reAnchorKick, 16);
      setTimeout(reAnchorKick, 100);
    };

    document.addEventListener('focusin', onFocusEvent, true);
    document.addEventListener('focusout', onFocusEvent, true);
    document.addEventListener('pointerdown', onPointerDown, true);

    return () => {
      vv.removeEventListener('resize', update);
      document.removeEventListener('focusin', onFocusEvent, true);
      document.removeEventListener('focusout', onFocusEvent, true);
      document.removeEventListener('pointerdown', onPointerDown, true);
      root.style.setProperty('--kb-offset', '0px');
      root.style.setProperty(
        '--composer-bottom-pad',
        'max(env(safe-area-inset-bottom), 12px)',
      );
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
    // In any headless / lite context we skip ALL of: service-worker
    // registration, push subscription, badge clearing, and the
    // visibilitychange listener that triggers them. They're remaining
    // sources of background work that could pressure a software-rendered
    // headless Chromium beyond its memory budget.
    if (skipCanvases) return undefined;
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
  }, [deviceId, skipCanvases]);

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

  // Get the actual scroll container. Since iOS PWA overscroll on the
  // DOCUMENT exposes the solid `--bg-3` background at the top/bottom
  // ("green band on overscroll up" bug), html / body have `overflow:
  // hidden` and scroll has been moved into `.app-shell`. All scroll
  // operations must operate on that element, NOT on `window`.
  const getScrollEl = () => document.querySelector('.app-shell');

  // Reusable "fast scroll to bottom" — 250 ms ease-out cubic on the
  // .app-shell scrollTop. Used both for the initial cinematic intro AND
  // every time THIS device sends a new message. Returns a cleanup function.
  const fastScrollToBottom = (allowCancel = true) => {
    const sc = getScrollEl();
    if (!sc) return () => {};
    const startY = sc.scrollTop || 0;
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
      sc.addEventListener('touchstart', cancel, { passive: true, once: true });
      sc.addEventListener('wheel', cancel, { passive: true, once: true });
    }

    const step = (now) => {
      if (cancelled) return;
      const elapsed = now - t0;
      const t = Math.min(1, elapsed / duration);
      const eased = 1 - Math.pow(1 - t, 3);
      sc.scrollTop = startY + distance * eased;
      if (t < 1) {
        requestAnimationFrame(step);
      } else if (allowCancel) {
        sc.removeEventListener('touchstart', cancel);
        sc.removeEventListener('wheel', cancel);
      }
    };
    requestAnimationFrame(step);

    return () => {
      cancel();
      if (allowCancel) {
        sc.removeEventListener('touchstart', cancel);
        sc.removeEventListener('wheel', cancel);
      }
    };
  };

  // Helper: is the user currently within `tolerance` px of the bottom?
  // Used both for the "other side just posted" auto-scroll rule and the
  // "own post just got its translation populated" rule.
  const isNearBottom = (tolerance = 200) => {
    const sc = getScrollEl();
    if (!sc) return true;
    return sc.scrollHeight - sc.scrollTop - sc.clientHeight < tolerance;
  };

  // Helper: is the user "within N messages of the bottom"? We measure
  // the top offset of the Nth-from-last chat bubble in the live DOM and
  // check whether the user's current scroll position has scrolled past
  // it. Used by the received-message auto-scroll rule: scroll for ALL
  // received messages UNLESS the user is more than 10 messages up.
  const isWithinNMessagesFromBottom = (n = 10) => {
    const sc = getScrollEl();
    if (!sc) return true;
    // Bubbles carry data-testid="chat-post-bubble" on every post (see
    // /app/frontend/src/constants/testIds/chat.js → postBubble).
    const bubbles = document.querySelectorAll(
      '[data-testid="chat-post-bubble"]',
    );
    if (bubbles.length === 0) return true;
    if (bubbles.length <= n) return true; // not enough posts to be "10 up"

    const targetIdx = bubbles.length - 1 - n; // the Nth-from-last bubble
    const targetEl = bubbles[targetIdx];
    if (!targetEl) return true;
    const targetTop = targetEl.getBoundingClientRect().top + sc.scrollTop;
    // User counts as "within N from bottom" if their visible window
    // already reaches that target bubble.
    return sc.scrollTop + sc.clientHeight >= targetTop;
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
      const sc = getScrollEl();
      if (sc) sc.scrollTop = 0;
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
      // SW push-received nudge). Fire the receive sound first — the
      // marimba ding. No-op when iOS ring switch is off.
      playReceived();
      // Then apply the auto-scroll rule the user actually wants:
      //   SCROLL TO BOTTOM for ALL received messages, except when the
      //   user is reading 10+ messages up in history (they're clearly
      //   intentionally scrolled away and we shouldn't yank them).
      if (isWithinNMessagesFromBottom(10)) {
        const t = setTimeout(() => fastScrollToBottom(false), 30);
        return () => clearTimeout(t);
      }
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
    <div className="app-frame" data-testid={CHAT.page}>
      {/* SplashScreen, BackgroundGradient, and the canvases are all
          `position: fixed` full-screen layers. They MUST NOT be
          descendants of `.app-shell` because `.app-shell` is
          `overflow-y: auto` — and iOS Safari clips `position: fixed`
          descendants to their nearest scrolling ancestor. That clipping
          is what was leaving a green bar at the bottom (body's solid
          --bg-3 showing where the gradient was cut off) and what made
          the gradient appear to "stop" behind the composer pill. By
          putting them as direct children of the non-scrolling
          `.app-frame` wrapper, they extend correctly to every edge of
          the screen including the safe-area-inset zones. */}
      <SplashScreen />
      {!liteMode && <BackgroundGradient />}
      {!skipCanvases && <SparkleRainCanvas />}
      {!skipCanvases && <CursorTrail />}
      {/* Title is FIXED at the top of the viewport, OUTSIDE
          `.app-shell` so that iOS's rubber-band overscroll inside the
          shell cannot move it. Background-paints the same gradient pixels
          as `.bg-stage` via `.app-title::before`, so the strip looks like
          a continuation of the page gradient. The `.app-page` reserves
          space for it via padding-top. */}
      <h1 className="app-title" data-testid={CHAT.title}>
        danya 🖤 rachel
      </h1>
      <div className="app-shell">
        <div className="app-page">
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
      </div>
      <Composer onSent={handleSent} deviceId={deviceId} />
      <Toaster richColors position="top-center" />
    </div>
  );
}

function App() {
  // Apply the day/night palette based on local time of day
  // (07:00–20:59 = day, 21:00–06:59 = night). The hook re-evaluates
  // every 60 s and on tab visibility change, so a sleeping phone flips
  // on wake.
  useTimeOfDayTheme();
  // Publish `--app-stable-h` on <html> as the LARGEST window.innerHeight
  // ever observed. Used by the gradient-painting layers so the gradient
  // never compresses when iOS Safari (PWA standalone) collapses every
  // viewport unit during keyboard show. See useStableViewportHeight.js.
  useStableViewportHeight();
  return <Home />;
}

export default App;
