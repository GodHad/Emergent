// Service worker for danya 🖤 rachel
// Handles incoming push notifications, sets the iOS PWA badge counter,
// and brings the app to the foreground when a notification is tapped.
//
// SW_VERSION is bumped on every meaningful change so iOS Safari re-fetches
// the worker file and the install/activate handlers re-run. iOS PWAs aggressively
// cache the SW; bumping this string is the surest way to invalidate that cache.
const SW_VERSION = '2026-06-03-v13-zws-title';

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
  // Always parse defensively — even if payload parsing fails, iOS requires
  // a userVisibleOnly push to display a notification or it may eventually
  // revoke the subscription permission.
  //
  // Banner formatting contract (matches /app/backend/server.py):
  //   Line 1 (bold): payload.title  — sender identity, e.g. "danya"
  //   Line 2:        payload.body   — "1 new message" / "N new messages"
  // We NEVER fall back to "🖤" as the title because the user explicitly
  // asked for a clean 2-line banner with no emoji noise. "new message"
  // is the neutral, descriptive fallback.
  //
  // In-app suppression contract:
  //   If the app is currently OPEN AND VISIBLE (the user is actively in
  //   the chat) we do NOT show a banner — it's redundant noise. The badge
  //   still updates and the app refetches via its 8s poll. The backend
  //   may set `force_show: true` on payloads that MUST always render
  //   (e.g. the one-time "notifications enabled" confirmation right after
  //   the user taps the enable pill).
  let payload = {};
  try {
    if (event.data) {
      try {
        payload = event.data.json();
      } catch (_jsonErr) {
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

  // 2-line iOS banner contract (round-8 — regular-weight message).
  //
  // Backend now sends:
  //   title = "\u200B"  (zero-width space — keeps the title slot non-empty
  //                       so iOS won't auto-fill it with "From <name>",
  //                       but renders invisibly)
  //   body  = "N new messages"  (regular-weight count line)
  //
  // We pass both through verbatim. The body is ALWAYS non-empty in this
  // contract, so the includeBody flag is `true`, but we still keep the
  // conditional in showNotification below as a safety net.
  const rawTitle = typeof payload.title === 'string' ? payload.title : '';
  const title = rawTitle;
  const rawBody = typeof payload.body === 'string' ? payload.body : '';
  const includeBody = rawBody.length > 0;
  const tag = payload.tag || 'danya-rachel-post';
  const badgeCount = Number(payload.badge_count) || 0;
  const url = payload.url || '/';
  const forceShow = payload.force_show === true;

  const work = (async () => {
    // Inspect all open client windows. A client is "actively in-app" if
    // it's visible AND focused. matchAll with includeUncontrolled:true
    // sees windows even before they've fully claimed control of the SW.
    let inApp = false;
    let clientList = [];
    try {
      clientList = await self.clients.matchAll({
        type: 'window',
        includeUncontrolled: true,
      });
      inApp = clientList.some(
        (c) => c.visibilityState === 'visible' && c.focused === true,
      );
    } catch (_e) {
      inApp = false;
    }

    // Always tell any open client a new push landed — lets the app
    // refresh its feed instantly instead of waiting for the next 8s poll.
    for (const c of clientList) {
      try {
        c.postMessage({
          type: 'push-received',
          post_id: payload.post_id || null,
          badge_count: badgeCount,
        });
      } catch (_e) {
        /* no-op */
      }
    }

    // Update the OS badge regardless of whether we show a banner.
    try {
      if (badgeCount > 0 && self.navigator && 'setAppBadge' in self.navigator) {
        await self.navigator.setAppBadge(badgeCount);
      } else if (badgeCount === 0 && self.navigator && 'clearAppBadge' in self.navigator) {
        await self.navigator.clearAppBadge();
      }
    } catch (_e) {
      /* Badging unsupported on this device — silently ignore. */
    }

    // Decide whether to display the visible banner.
    //   - If forceShow is true → ALWAYS show (one-shot test pushes).
    //   - Else if user is actively in the app → SUPPRESS (in-app pushes are
    //     redundant; badge + app refresh are enough).
    //   - Else → show normally.
    if (!forceShow && inApp) {
      return;
    }

    try {
      // Build options without `body` when the backend marked it blank.
      // This is essential for the 2-line iOS banner: any string for
      // `body` — including "" — causes iOS to reserve a third row.
      const opts = {
        tag,
        renotify: true,
        icon: '/icon-512.png',
        badge: '/icon-192.png',
        requireInteraction: false,
        data: { url, post_id: payload.post_id || null, sw_version: SW_VERSION },
      };
      if (includeBody) opts.body = rawBody;
      await self.registration.showNotification(title, opts);
    } catch (err) {
      // Without ANY notification, iOS will eventually drop the push
      // permission, so render a barebones banner as a last resort.
      try {
        await self.registration.showNotification('new message', {
          body: 'new post',
          tag: 'danya-rachel-fallback',
          icon: '/icon-512.png',
          data: { fallback: true, error: String(err) },
        });
      } catch (_e) {
        /* nothing more we can do */
      }
    }
  })();

  event.waitUntil(work);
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
