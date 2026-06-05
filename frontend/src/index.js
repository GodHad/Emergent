import React from "react";
import ReactDOM from "react-dom/client";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import "@/index.css";
import App from "@/App";
import VerificationGate from "@/components/VerificationGate";
import { useTimeOfDayTheme } from "@/lib/theme";
import { useStableViewportHeight } from "@/lib/useStableViewportHeight";

const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      staleTime: 60_000,
      refetchOnWindowFocus: false,
    },
  },
});

/* GlobalEnvironment
   -----------------
   Hooks that MUST run before anything else (including the
   VerificationGate) so the page's visual environment is fully
   established before any UI mounts:
     • useTimeOfDayTheme()      — sets <html data-theme="day|night">
                                   which drives the colour palette.
     • useStableViewportHeight() — publishes `--app-stable-h` on <html>
                                   so the gradient never compresses
                                   when iOS shrinks the viewport for
                                   the keyboard.

   Why above the VerificationGate? The gate's <input> auto-focuses on
   mount, which opens the iOS keyboard BEFORE <App /> would otherwise
   mount. If `useStableViewportHeight` first ran inside <App /> (after
   the gate unmounts), its initial measurement could be taken while
   the keyboard is still closing — pinning `--app-stable-h` to a too-
   small value and exposing `.bg-stage__floor`'s pink background-color
   fallback at the bottom of the screen ("pink shelf" bug).

   Putting the hooks here means they run at the very first React render
   pass, BEFORE the gate's input has had a chance to open the keyboard.
   The initial measurement of `window.innerHeight` captures the true
   full-screen value, and the hook is hardened with a `screen.height`
   floor as further insurance. */
function GlobalEnvironment({ children }) {
  useTimeOfDayTheme();
  useStableViewportHeight();
  return children;
}

const root = ReactDOM.createRoot(document.getElementById("root"));
root.render(
  <React.StrictMode>
    <QueryClientProvider client={queryClient}>
      <GlobalEnvironment>
        {/* One-time verification gate. Wraps App so that until the user
            has answered the gate's question correctly, App never mounts
            (no API calls, no effects, nothing). After a correct answer,
            a localStorage flag is set and App mounts as usual on this
            and all future visits. See components/VerificationGate.js. */}
        <VerificationGate>
          <App />
        </VerificationGate>
      </GlobalEnvironment>
    </QueryClientProvider>
  </React.StrictMode>,
);
