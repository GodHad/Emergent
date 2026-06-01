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
    // Two different but related problems this addresses:
    //
    //  A) Safari bookmark mode: iOS shows a bottom URL bar that the user
    //     would otherwise have to swipe away.
    //  B) True PWA standalone mode: on initial paint iOS sometimes
    //     under-calculates the viewport height by the safe-area-inset-bottom,
    //     leaving a white strip at the home-indicator zone until the
    //     first real scroll triggers a viewport recalc.
    //
    // Solution for both: programmatically nudge the scroll position after
    // first paint AND on the first user touch. iOS treats this as a real
    // scroll event and recalculates the viewport.
    const isStandalone =
      window.matchMedia?.('(display-mode: standalone)').matches ||
      window.navigator?.standalone === true;

    // Ensure document is taller than viewport so the scroll has somewhere
    // to go. We keep this only briefly so it doesn't add a permanent gap.
    const prevMinHeight = document.body.style.minHeight;
    document.body.style.minHeight = `calc(100vh + 120px)`;

    const nudge = () => {
      try {
        // Scroll down a bit then back up — this forces iOS to recalculate
        // the viewport and re-paint the safe-area-inset-bottom region.
        window.scrollTo(0, 60);
        requestAnimationFrame(() => {
          window.scrollTo(0, isStandalone ? 0 : 60);
        });
      } catch (_e) {
        /* no-op */
      }
    };

    const timers = [
      setTimeout(nudge, 50),
      setTimeout(nudge, 200),
      setTimeout(nudge, 600),
      setTimeout(nudge, 1200),
    ];

    // Re-fire on the first real user touch (iOS honours scroll then).
    const onFirstTouch = () => {
      nudge();
      // Restore natural body height now that the white strip is gone.
      document.body.style.minHeight = prevMinHeight;
      window.removeEventListener('touchstart', onFirstTouch);
      window.removeEventListener('click', onFirstTouch);
    };
    window.addEventListener('touchstart', onFirstTouch, { passive: true, once: true });
    window.addEventListener('click', onFirstTouch, { once: true });

    return () => {
      timers.forEach(clearTimeout);
      window.removeEventListener('touchstart', onFirstTouch);
      window.removeEventListener('click', onFirstTouch);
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
