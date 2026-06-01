// Push-notification helpers for danya 🖤 rachel.
//
// Wraps the boilerplate around:
//   - service-worker registration
//   - PushManager.subscribe with VAPID
//   - posting the subscription up to /api/push/subscribe
//   - badge-count clearing
//
// Designed so the UI just calls high-level functions and gets back a
// boolean / promise — no awareness of the low-level Web Push primitives.

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL || '';
const SW_URL = '/sw.js';

function urlBase64ToUint8Array(base64String) {
  const padding = '='.repeat((4 - (base64String.length % 4)) % 4);
  const base64 = (base64String + padding).replace(/-/g, '+').replace(/_/g, '/');
  const rawData = atob(base64);
  const arr = new Uint8Array(rawData.length);
  for (let i = 0; i < rawData.length; ++i) arr[i] = rawData.charCodeAt(i);
  return arr;
}

export function isPushSupported() {
  return (
    typeof window !== 'undefined' &&
    'serviceWorker' in navigator &&
    'PushManager' in window &&
    'Notification' in window
  );
}

export function isStandalonePWA() {
  if (typeof window === 'undefined') return false;
  return (
    window.matchMedia?.('(display-mode: standalone)').matches ||
    window.navigator?.standalone === true
  );
}

export function notificationPermission() {
  if (typeof Notification === 'undefined') return 'unsupported';
  return Notification.permission; // 'default' | 'granted' | 'denied'
}

export async function registerServiceWorker() {
  if (!('serviceWorker' in navigator)) return null;
  try {
    const reg = await navigator.serviceWorker.register(SW_URL, { scope: '/' });
    // Force a network check for an updated SW on every launch. iOS PWAs
    // otherwise only check ~once per day, so a fresh redeploy can stay
    // invisible to the device for a long time. This is cheap (304s usually).
    try {
      await reg.update();
    } catch (_e) {
      /* no-op — network or rate-limit; not fatal */
    }
    return reg;
  } catch (e) {
    console.warn('SW register failed:', e);
    return null;
  }
}

export async function getVapidPublicKey() {
  const res = await fetch(`${BACKEND_URL}/api/push/vapid-public-key`);
  if (!res.ok) throw new Error('vapid-public-key fetch failed');
  const data = await res.json();
  return data.key;
}

/**
 * Subscribe this device for push notifications. Returns true on success.
 *
 * Throws a descriptive Error if anything fails, so the caller can surface
 * a specific toast (e.g. "service worker failed", "subscribe blocked").
 *
 * @param {string} deviceId  - persistent client device ID (from lib/deviceId)
 * @param {object} [opts]
 * @param {boolean} [opts.force=false]
 *   When true (used when the user explicitly taps the "enable notifications"
 *   pill), the function unsubscribes any existing browser PushSubscription
 *   FIRST and then creates a fresh one — guaranteeing the new subscription
 *   is tied to the backend's CURRENT VAPID public key. Without this, an
 *   existing subscription left over from an earlier (broken) backend
 *   keypair will keep returning HTTP 400 / 410 from Apple Push Service
 *   because the cached `applicationServerKey` on the browser side no
 *   longer matches the JWT signature the backend produces.
 */
export async function subscribeForPush(deviceId, opts = {}) {
  const { force = false } = opts;
  if (!isPushSupported()) {
    throw new Error('push not supported on this device');
  }

  // 1) Ask the user. iOS shows its native sheet here on first call.
  const perm = await Notification.requestPermission();
  if (perm !== 'granted') {
    // Permission either denied or dismissed. Caller decides how to surface.
    return false;
  }

  // 2) Register / get the service worker.
  const reg = await registerServiceWorker();
  if (!reg) {
    throw new Error('service worker registration failed');
  }

  // Wait for SW to be active.
  await navigator.serviceWorker.ready;

  // 3) Subscribe with VAPID.
  const vapidPublicKey = await getVapidPublicKey();
  if (!vapidPublicKey) {
    throw new Error('vapid key not available');
  }

  let subscription = await reg.pushManager.getSubscription();
  if (subscription) {
    if (force) {
      // Always tear down + re-create the subscription on an explicit user
      // request, regardless of whether the cached key looks "correct" — the
      // browser-side comparison is unreliable across browser builds.
      try {
        await subscription.unsubscribe();
      } catch (_e) {
        /* no-op */
      }
      subscription = null;
    } else {
      // Soft path (e.g. silent re-subscribe on launch): only resubscribe
      // when the cached applicationServerKey definitively doesn't match.
      try {
        const existingKey = subscription.options?.applicationServerKey;
        const wantKey = urlBase64ToUint8Array(vapidPublicKey);
        const stale =
          !existingKey ||
          new Uint8Array(existingKey).toString() !== wantKey.toString();
        if (stale) {
          await subscription.unsubscribe();
          subscription = null;
        }
      } catch (_e) {
        /* If comparison fails, keep whatever we have. */
      }
    }
  }
  if (!subscription) {
    subscription = await reg.pushManager.subscribe({
      userVisibleOnly: true,
      applicationServerKey: urlBase64ToUint8Array(vapidPublicKey),
    });
  }

  // 4) Send subscription up to the backend so it can target this device.
  const resp = await fetch(`${BACKEND_URL}/api/push/subscribe`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      device_id: deviceId,
      subscription: subscription.toJSON(),
      name: '',
    }),
  });
  if (!resp.ok) {
    throw new Error(`backend rejected subscription: HTTP ${resp.status}`);
  }

  return true;
}

/**
 * Reset the unread-count badge for this device.
 * Called when the app opens to acknowledge any unread posts.
 */
export async function clearBadge(deviceId) {
  // Clear the local OS-level badge first (instant feedback).
  try {
    if (navigator && 'clearAppBadge' in navigator) {
      await navigator.clearAppBadge();
    }
  } catch (e) {
    /* no-op */
  }
  // Tell the SW to clear too (in case the OS surface differs).
  try {
    const reg = await navigator.serviceWorker?.getRegistration();
    reg?.active?.postMessage?.({ type: 'clear-badge' });
  } catch (e) {
    /* no-op */
  }
  // Reset the server-side counter.
  try {
    await fetch(`${BACKEND_URL}/api/push/clear-badge/${encodeURIComponent(deviceId)}`, {
      method: 'POST',
    });
  } catch (e) {
    /* no-op */
  }
}

/**
 * Returns true if this device is already subscribed for push.
 */
export async function isAlreadySubscribed() {
  if (!isPushSupported()) return false;
  try {
    const reg = await navigator.serviceWorker.getRegistration();
    if (!reg) return false;
    const sub = await reg.pushManager.getSubscription();
    return !!sub && Notification.permission === 'granted';
  } catch (e) {
    return false;
  }
}
