import React, { useEffect, useMemo, useRef, useState } from 'react';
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
  // Lazy-init from localStorage so the feed shows INSTANTLY on every launch,
  // long before the first network fetch resolves.
  const [posts, setPosts] = useState(() => readCachedPosts() || []);
  const [loading, setLoading] = useState(() => readCachedPosts() === null);
  const deviceId = useDeviceId();
  const feedEndRef = useRef(null);
  const scrolledByUserRef = useRef(false);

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
    vv.addEventListener('scroll', update);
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
      vv.removeEventListener('scroll', update);
      document.removeEventListener('focusin', onFocusEvent, true);
      document.removeEventListener('focusout', onFocusEvent, true);
      root.style.setProperty('--kb-offset', '0px');
    };
  }, []);

  // Register the service worker on mount and clear any pending badge.
  // The SW handles incoming push notifications and OS badge updates.
  // Also auto-requests notification permission on the user's first gesture
  // (iOS only allows permission prompts during a real user-initiated event).
  useEffect(() => {
    if (typeof window === 'undefined') return undefined;
    registerServiceWorker().catch(() => {});

    // Whenever the app becomes visible (open from background or tab switch),
    // clear the unread badge for this device.
    const onVisible = () => {
      if (document.visibilityState === 'visible') {
        clearBadge(deviceId).catch(() => {});
      }
    };
    onVisible();
    document.addEventListener('visibilitychange', onVisible);

    // Auto-enable push notifications on the user's first tap anywhere —
    // no button, no prompt, no extra dialog. iOS will show its native
    // "Allow notifications?" sheet exactly once; user just taps Allow.
    let firstGestureHandler = null;
    if (
      isPushSupported() &&
      isStandalonePWA() &&
      typeof Notification !== 'undefined' &&
      Notification.permission === 'default'
    ) {
      firstGestureHandler = () => {
        document.removeEventListener('touchstart', firstGestureHandler);
        document.removeEventListener('click', firstGestureHandler);
        subscribeForPush(deviceId).catch(() => {});
      };
      document.addEventListener('touchstart', firstGestureHandler, { passive: true, once: true });
      document.addEventListener('click', firstGestureHandler, { once: true });
    }

    return () => {
      document.removeEventListener('visibilitychange', onVisible);
      if (firstGestureHandler) {
        document.removeEventListener('touchstart', firstGestureHandler);
        document.removeEventListener('click', firstGestureHandler);
      }
    };
  }, [deviceId]);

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
    load();
    // Light polling for cross-device updates (no websockets in v1).
    const t = setInterval(load, 8000);
    return () => {
      mounted = false;
      clearInterval(t);
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  useEffect(() => {
    // Scroll to bottom on new posts unless user explicitly scrolled up.
    if (!feedEndRef.current) return;
    const sc = document.scrollingElement || document.documentElement;
    const nearBottom = sc.scrollHeight - sc.scrollTop - sc.clientHeight < 400;
    if (nearBottom || !scrolledByUserRef.current) {
      requestAnimationFrame(() => {
        feedEndRef.current?.scrollIntoView({ behavior: 'smooth', block: 'end' });
      });
    }
  }, [posts.length]);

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
      <Composer onSent={handleSent} deviceId={deviceId} />
      <Toaster richColors position="top-center" />
    </div>
  );
}

function App() {
  return <Home />;
}

export default App;
