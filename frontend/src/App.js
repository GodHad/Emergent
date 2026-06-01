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
import { CHAT } from '@/constants/testIds';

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
  const [posts, setPosts] = useState([]);
  const [loading, setLoading] = useState(true);
  const deviceId = useDeviceId();
  const feedEndRef = useRef(null);
  const scrolledByUserRef = useRef(false);

  useEffect(() => {
    // iOS viewport-fix hack.
    //
    // Two related problems addressed:
    //
    //  A) Safari bookmark mode: iOS shows a bottom URL bar that the user
    //     would otherwise have to swipe away.
    //  B) True PWA standalone mode: every time the viewport changes
    //     (initial load, keyboard appears, keyboard dismisses, orientation
    //     change), iOS sometimes under-paints the safe-area-inset-bottom,
    //     leaving a white strip at the home-indicator zone until the user
    //     manually scrolls.
    //
    // Solution: programmatically force a scroll + a CSS repaint on the
    // background layer every time the viewport changes. The body is kept
    // permanently slightly taller than the viewport so that the programmatic
    // scroll always has somewhere to go (otherwise scrollTo silently fails).
    const isStandalone =
      window.matchMedia?.('(display-mode: standalone)').matches ||
      window.navigator?.standalone === true;

    // Permanently ensure body is taller than viewport. This is a few
    // pixels of extra scroll room (invisible thanks to the fixed background)
    // but it guarantees programmatic scrolls always succeed.
    const prevMinHeight = document.body.style.minHeight;
    document.body.style.minHeight = `calc(100vh + 120px)`;

    const nudge = () => {
      try {
        // Strategy 1: scroll down then back up — forces iOS to recalc the
        // viewport and re-paint the safe-area-inset-bottom region.
        const currentY = window.scrollY || 0;
        window.scrollTo(0, Math.max(currentY + 60, 60));
        requestAnimationFrame(() => {
          window.scrollTo(0, currentY);
        });

        // Strategy 2 (belt-and-suspenders): jitter the bg-stage transform
        // by a sub-pixel amount to force iOS to repaint that fixed element,
        // which sometimes fails after keyboard show/hide animations.
        const bg = document.querySelector('.bg-stage');
        if (bg) {
          bg.style.transform = 'translate3d(0, 0.01px, 0)';
          requestAnimationFrame(() => {
            if (bg) bg.style.transform = '';
          });
        }
      } catch (_e) {
        /* no-op */
      }
    };

    // Fire on initial load — multiple times to catch iOS at the right moment.
    const initialTimers = [
      setTimeout(nudge, 50),
      setTimeout(nudge, 200),
      setTimeout(nudge, 600),
      setTimeout(nudge, 1200),
    ];

    // Fire on first real user touch (helps Safari URL-bar dismissal too).
    const onFirstTouch = () => {
      nudge();
      window.removeEventListener('touchstart', onFirstTouch);
      window.removeEventListener('click', onFirstTouch);
    };
    window.addEventListener('touchstart', onFirstTouch, { passive: true, once: true });
    window.addEventListener('click', onFirstTouch, { once: true });

    // Fire on every viewport change (keyboard show/hide, rotation, etc.).
    let viewportTimer = null;
    const onViewportChange = () => {
      clearTimeout(viewportTimer);
      // Multiple fires at different timings to catch iOS's keyboard-animation
      // paint passes: during, just after, and well after settling.
      nudge();
      viewportTimer = setTimeout(() => {
        nudge();
        setTimeout(nudge, 150);
        setTimeout(nudge, 400);
        setTimeout(nudge, 800);
      }, 50);
    };

    if (window.visualViewport) {
      window.visualViewport.addEventListener('resize', onViewportChange);
      window.visualViewport.addEventListener('scroll', onViewportChange);
    }
    window.addEventListener('resize', onViewportChange);
    window.addEventListener('orientationchange', onViewportChange);

    // Catch keyboard show/hide via input focus events (very reliable on iOS).
    const onFocusEvent = (e) => {
      const tag = e.target?.tagName;
      if (tag === 'INPUT' || tag === 'TEXTAREA') {
        // Keyboard is animating — multiple nudges to catch its paint pass.
        nudge();
        setTimeout(nudge, 100);
        setTimeout(nudge, 300);
        setTimeout(nudge, 600);
        setTimeout(nudge, 1000);
      }
    };
    document.addEventListener('focusin', onFocusEvent, true);
    document.addEventListener('focusout', onFocusEvent, true);

    return () => {
      initialTimers.forEach(clearTimeout);
      clearTimeout(viewportTimer);
      window.removeEventListener('touchstart', onFirstTouch);
      window.removeEventListener('click', onFirstTouch);
      if (window.visualViewport) {
        window.visualViewport.removeEventListener('resize', onViewportChange);
        window.visualViewport.removeEventListener('scroll', onViewportChange);
      }
      window.removeEventListener('resize', onViewportChange);
      window.removeEventListener('orientationchange', onViewportChange);
      document.removeEventListener('focusin', onFocusEvent, true);
      document.removeEventListener('focusout', onFocusEvent, true);
      document.body.style.minHeight = prevMinHeight;
    };
  }, []);

  useEffect(() => {
    let mounted = true;
    async function load() {
      try {
        const resp = await http.get('/posts');
        if (!mounted) return;
        setPosts(resp.data || []);
      } catch (_e) {
        if (mounted) setPosts([]);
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
      return [...prev, newPost];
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
