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
 * @param {string} deviceId  - persistent client device ID (from lib/deviceId)
 * @param {string} name      - sender display name shown in notifications
 */
export async function subscribeForPush(deviceId, name) {
  if (!isPushSupported()) return false;

  // 1) Ask the user.
  const perm = await Notification.requestPermission();
  if (perm !== 'granted') return false;

  // 2) Register / get the service worker.
  const reg = await registerServiceWorker();
  if (!reg) return false;

  // Wait for SW to be active.
  await navigator.serviceWorker.ready;

  // 3) Subscribe with VAPID.
  const vapidPublicKey = await getVapidPublicKey();
  let subscription = await reg.pushManager.getSubscription();
  if (!subscription) {
    subscription = await reg.pushManager.subscribe({
      userVisibleOnly: true,
      applicationServerKey: urlBase64ToUint8Array(vapidPublicKey),
    });
  }

  // 4) Send subscription up to the backend so it can target this device.
  await fetch(`${BACKEND_URL}/api/push/subscribe`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      device_id: deviceId,
      subscription: subscription.toJSON(),
      name: (name || '').trim(),
    }),
  });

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
