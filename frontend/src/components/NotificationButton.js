import React, { useEffect, useState } from 'react';
import { Bell, BellOff } from 'lucide-react';
import {
  isPushSupported,
  isStandalonePWA,
  notificationPermission,
  subscribeForPush,
  isAlreadySubscribed,
} from '@/lib/pushNotifications';

/**
 * Tiny pill that lets the user enable iOS push notifications inside the
 * installed PWA. Shows only when:
 *   1. The app is running in PWA standalone mode
 *   2. The browser supports Push + Notification APIs
 *   3. The user hasn't already granted permission (or hasn't subscribed yet)
 *
 * On tap: prompts for a display name, then asks iOS for permission, then
 * subscribes the device for push.
 */
export const NotificationButton = ({ deviceId }) => {
  const [supported, setSupported] = useState(false);
  const [inPwa, setInPwa] = useState(false);
  const [subscribed, setSubscribed] = useState(false);
  const [perm, setPerm] = useState('default');
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    setSupported(isPushSupported());
    setInPwa(isStandalonePWA());
    setPerm(notificationPermission());
    (async () => {
      const already = await isAlreadySubscribed();
      setSubscribed(already);
    })();
  }, []);

  // Only show this UI inside the installed PWA.
  if (!supported || !inPwa) return null;
  // If permission is permanently denied there's nothing the app can do.
  if (perm === 'denied') return null;
  // Already subscribed — hide the prompt.
  if (subscribed) return null;

  const handleEnable = async () => {
    if (busy) return;
    setBusy(true);
    try {
      // eslint-disable-next-line no-alert
      const rawName = window.prompt(
        'what should we call you in notifications?\n(e.g. danya or rachel)',
        '',
      );
      if (rawName === null) {
        setBusy(false);
        return;
      }
      const name = (rawName || '').trim().slice(0, 40);
      const ok = await subscribeForPush(deviceId, name);
      setSubscribed(ok);
      setPerm(notificationPermission());
    } finally {
      setBusy(false);
    }
  };

  return (
    <button
      type="button"
      onClick={handleEnable}
      disabled={busy}
      data-testid="notification-enable-btn"
      className="notif-btn"
      aria-label="enable notifications"
    >
      {perm === 'granted' ? (
        <BellOff size={14} strokeWidth={1.8} />
      ) : (
        <Bell size={14} strokeWidth={1.8} />
      )}
      <span>{busy ? 'enabling...' : 'enable notifications'}</span>
    </button>
  );
};
