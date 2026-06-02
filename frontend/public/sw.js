// Service worker for danya 🖤 rachel
// Handles incoming push notifications, sets the iOS PWA badge counter,
// and brings the app to the foreground when a notification is tapped.
//
// SW_VERSION is bumped on every meaningful change so iOS Safari re-fetches
// the worker file and the install/activate handlers re-run. iOS PWAs aggressively
// cache the SW; bumping this string is the surest way to invalidate that cache.
const SW_VERSION = '2026-06-02-v4-clean-banner';

/* eslint-disable no-restricted-globals */
self.addEventListener('install', (event) => {
  // Activate immediately so the very first notification works — and so that
  // the new SW takes over from any older cached version on iOS PWA launch.
  event.waitUntil(self.skipWaiting());
});

self.addEventListener('activate', (event) => {
  event.waitUntil(
    (async () => {
      try {
        await self.clients.claim();
      } catch (_e) {
        /* no-op */
      }
    })(),
  );
});

// Browser receives a push from the server. Show a banner + bump the badge.
self.addEventListener('push', (event) => {
  // Always show *something* — even if payload parsing fails, iOS requires
  // a userVisibleOnly push to display a notification or it may revoke the
  // subscription permission. So we have a defensive fallback path.
  //
  // Banner formatting contract (matches /app/backend/server.py):
  //   Line 1 (bold): payload.title  — sender identity, e.g. "danya"
  //   Line 2:        payload.body   — "1 new message" / "N new messages"
  // We NEVER fall back to "🖤" as the title because the user explicitly
  // asked for a clean 2-line banner with no emoji noise. "new message"
  // is the neutral, descriptive fallback.
  let payload = {};
  try {
    if (event.data) {
      try {
        payload = event.data.json();
      } catch (_jsonErr) {
        // Maybe plain text — try that next.
        try {
          payload = { title: 'new message', body: event.data.text() || 'new post' };
        } catch (_textErr) {
          payload = { title: 'new message', body: 'new post' };
        }
      }
    }
  } catch (_outerErr) {
    payload = { title: 'new message', body: 'new post' };
  }

  const title = payload.title || 'new message';
  const body = payload.body || 'new post';
  const tag = payload.tag || 'danya-rachel-post';
  const badgeCount = Number(payload.badge_count) || 0;
  const url = payload.url || '/';

  const notificationPromise = self.registration
    .showNotification(title, {
      body,
      tag,
      renotify: true,
      icon: '/icon-512.png',
      badge: '/icon-192.png',
      // Keep alive while user reads it (default false dismisses fast on macOS).
      requireInteraction: false,
      data: { url, post_id: payload.post_id || null, sw_version: SW_VERSION },
    })
    .catch((err) => {
      // If showNotification fails (unusual), fall back to a barebones banner.
      // Without ANY notification, iOS will eventually drop the push permission.
      return self.registration.showNotification('new message', {
        body: 'new post',
        tag: 'danya-rachel-fallback',
        icon: '/icon-512.png',
        data: { fallback: true, error: String(err) },
      });
    });

  // iOS 16.4+ supports navigator.setAppBadge inside the service worker.
  const badgePromise = (async () => {
    try {
      if (badgeCount > 0 && self.navigator && 'setAppBadge' in self.navigator) {
        await self.navigator.setAppBadge(badgeCount);
      } else if (badgeCount === 0 && self.navigator && 'clearAppBadge' in self.navigator) {
        await self.navigator.clearAppBadge();
      }
    } catch (_e) {
      // Badging unsupported on this device — silently ignore.
    }
  })();

  event.waitUntil(Promise.all([notificationPromise, badgePromise]));
});

// User tapped the notification — focus the existing app window if any,
// otherwise open a new one.
self.addEventListener('notificationclick', (event) => {
  const targetUrl = (event.notification.data && event.notification.data.url) || '/';
  event.notification.close();

  event.waitUntil(
    self.clients.matchAll({ type: 'window', includeUncontrolled: true }).then((clientList) => {
      for (const c of clientList) {
        // Same-origin window? bring it to front and post a message so the
        // app can clear its in-app unread state.
        if ('focus' in c) {
          c.postMessage({ type: 'notification-click', url: targetUrl });
          return c.focus();
        }
      }
      if (self.clients.openWindow) {
        return self.clients.openWindow(targetUrl);
      }
      return null;
    }),
  );
});

// Listen for app-side commands (e.g. "clear the badge now that the app is open").
self.addEventListener('message', (event) => {
  const data = event.data || {};
  if (data.type === 'clear-badge') {
    try {
      if (self.navigator && 'clearAppBadge' in self.navigator) {
        self.navigator.clearAppBadge();
      }
    } catch (_e) {
      /* no-op */
    }
  }
  // Hook for the app to ask the SW what version it is — useful for
  // verifying that an update has actually taken over after a redeploy.
  if (data.type === 'ping-sw') {
    try {
      event.source?.postMessage({ type: 'pong-sw', version: SW_VERSION });
    } catch (_e) {
      /* no-op */
    }
  }
});
