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
import { NotificationButton } from '@/components/NotificationButton';
import { http } from '@/lib/api';
import { getDeviceId } from '@/lib/deviceId';
import { whichDateChanged } from '@/lib/formatTimes';
import { clearBadge, registerServiceWorker } from '@/lib/pushNotifications';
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

  // Register the service worker on mount and clear any pending badge.
  // The SW handles incoming push notifications and OS badge updates.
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
    onVisible(); // also clear on first mount
    document.addEventListener('visibilitychange', onVisible);
    return () => {
      document.removeEventListener('visibilitychange', onVisible);
    };
  }, [deviceId]);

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
        <NotificationButton deviceId={deviceId} />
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
