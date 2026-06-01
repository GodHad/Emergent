// Service worker for danya 🖤 rachel
// Handles incoming push notifications, sets the iOS PWA badge counter,
// and brings the app to the foreground when a notification is tapped.

/* eslint-disable no-restricted-globals */
self.addEventListener('install', (event) => {
  // Activate immediately so the very first notification works.
  self.skipWaiting();
});

self.addEventListener('activate', (event) => {
  event.waitUntil(self.clients.claim());
});

// Browser receives a push from the server. Show a banner + bump the badge.
self.addEventListener('push', (event) => {
  let payload = {};
  try {
    payload = event.data ? event.data.json() : {};
  } catch (e) {
    payload = { title: 'danya 🖤 rachel', body: 'new post' };
  }

  const title = payload.title || 'danya 🖤 rachel';
  const body = payload.body || 'new post';
  const tag = payload.tag || 'danya-rachel-post';
  const badgeCount = Number(payload.badge_count) || 0;
  const url = payload.url || '/';

  const notificationPromise = self.registration.showNotification(title, {
    body,
    tag,
    renotify: true,
    icon: '/icon-512.png',
    badge: '/icon-192.png',
    data: { url, post_id: payload.post_id || null },
  });

  // iOS 16.4+ supports navigator.setAppBadge inside the service worker.
  const badgePromise = (async () => {
    try {
      if (badgeCount > 0 && self.navigator && 'setAppBadge' in self.navigator) {
        await self.navigator.setAppBadge(badgeCount);
      } else if (badgeCount === 0 && self.navigator && 'clearAppBadge' in self.navigator) {
        await self.navigator.clearAppBadge();
      }
    } catch (e) {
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
    } catch (e) {
      /* no-op */
    }
  }
});
