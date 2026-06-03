"""
Render the 3rd composer button (AudioWaveIcon — record audio post) in its
REAL context: a 40×40 black circle floating in the translucent composer
bar at the bottom of the screen, with the other two composer buttons
(paperclip + mic) shown alongside for scale and context.

Section 1 — Gradient variants on the AudioWaveIcon (real black circle):
  B1 — d9dad6d  3-stop diagonal, lighter mint
  B2 — 8ab374b  3-stop diagonal, deeper mint
  B3 — 2b49581  vivid 6-stop swag w/ pink loop
  B4 — a5bcf73  vivid 6-stop swag w/ mint replacing pink (current swag)
  B5 — V4 4-stop horizontal (matches audio-bubble waveform + play/pause)

Output: /tmp/audiowave_btn_variants.png
"""
import asyncio
from playwright.async_api import async_playwright

GRADIENTS = [
    ("B1", "d9dad6d — 3-stop diagonal, lighter mint",
     "rotate(135)",
     [("0%", "#FF85C0"), ("50%", "#FFE49B"), ("100%", "#A8E6CF")]),
    ("B2", "8ab374b — 3-stop diagonal, deeper mint",
     "rotate(135)",
     [("0%", "#FF85C0"), ("50%", "#FFE49B"), ("100%", "#88E0B5")]),
    ("B3", "2b49581 — vivid 6-stop swag w/ pink loop",
     "rotate(135)",
     [("0%", "#FF66AC"), ("20%", "#FFE049"), ("40%", "#3FE2A5"),
      ("60%", "#FF66AC"), ("80%", "#FFE049"), ("100%", "#3FE2A5")]),
    ("B4", "a5bcf73 — vivid 6-stop swag, mint replaces pink (CURRENT day swag)",
     "rotate(135)",
     [("0%", "#FF66AC"), ("20%", "#FFE049"), ("40%", "#3FE2A5"),
      ("60%", "#3FE2A5"), ("80%", "#FFE049"), ("100%", "#3FE2A5")]),
    ("B5", "V4 — 4-stop horizontal (matches audio bubble waveform)",
     "rotate(0)",
     [("0%", "#FF85C0"), ("35%", "#FFC4A8"),
      ("70%", "#FFE49B"), ("100%", "#88E0B5")]),
]


def audiowave_icon(uid, transform, stops):
    """The AudioWaveIcon — 5 vertical bars — filled with the variant gradient."""
    stop_html = "".join(f'<stop offset="{o}" stop-color="{c}"/>' for o, c in stops)
    return f"""
    <svg width="20" height="20" viewBox="0 0 24 24">
      <defs>
        <linearGradient id="{uid}" gradientTransform="{transform}">{stop_html}</linearGradient>
      </defs>
      <g fill="url(#{uid})">
        <rect x="2"    y="10" width="2.6" height="4"  rx="1.3"/>
        <rect x="6.5"  y="7"  width="2.6" height="10" rx="1.3"/>
        <rect x="11"   y="3"  width="2.6" height="18" rx="1.3"/>
        <rect x="15.5" y="6"  width="2.6" height="12" rx="1.3"/>
        <rect x="20"   y="9"  width="2.6" height="6"  rx="1.3"/>
      </g>
    </svg>"""


def paperclip_demo():
    """Same demo paperclip / mic / textarea slot for visual context."""
    return """
    <button class="icon-btn">
      <svg width="20" height="20" viewBox="0 0 24 24">
        <defs>
          <linearGradient id="ppc" x1="0%" y1="0%" x2="0%" y2="100%">
            <stop offset="0%"   stop-color="#FF66AC"/>
            <stop offset="50%"  stop-color="#FFE049"/>
            <stop offset="100%" stop-color="#3FE2A5"/>
          </linearGradient>
        </defs>
        <path fill="none" stroke="url(#ppc)" stroke-width="2"
              stroke-linecap="round" stroke-linejoin="round"
              d="M21.44 11.05 12.25 20.24a5.5 5.5 0 1 1-7.78-7.78l9.19-9.19
                 a3.5 3.5 0 1 1 4.95 4.95L9.41 17.42a1.5 1.5 0 1 1-2.12-2.12l8.49-8.49"/>
      </svg>
    </button>
    <button class="icon-btn">
      <svg width="18" height="18" viewBox="0 0 24 24">
        <defs>
          <linearGradient id="pmc" gradientTransform="rotate(135)">
            <stop offset="0%"   stop-color="#FF66AC"/>
            <stop offset="20%"  stop-color="#FFE049"/>
            <stop offset="40%"  stop-color="#3FE2A5"/>
            <stop offset="60%"  stop-color="#3FE2A5"/>
            <stop offset="80%"  stop-color="#FFE049"/>
            <stop offset="100%" stop-color="#3FE2A5"/>
          </linearGradient>
        </defs>
        <path fill="url(#pmc)" d="M12 14a3 3 0 0 0 3-3V6a3 3 0 1 0-6 0v5a3 3 0 0 0 3 3Z"/>
        <path fill="none" stroke="url(#pmc)" stroke-width="2" stroke-linecap="round"
              d="M19 11a7 7 0 0 1-14 0M12 18v3M8 21h8"/>
      </svg>
    </button>"""


def variant_row(label, desc, transform, stops):
    return f"""
    <section class="row">
      <div class="vlabel">{label} — {desc}</div>
      <div class="composer">
        {paperclip_demo()}
        <button class="icon-btn icon-btn--target">
          {audiowave_icon('g-' + label, transform, stops)}
        </button>
        <div class="textbox">say something…</div>
      </div>
      <div class="chips">
        {"".join(f'<span class="chip" style="background:{c}">{c}</span>' for _, c in stops)}
      </div>
    </section>"""


HTML = f"""<!doctype html>
<html><head><meta charset="utf-8"><style>
  html, body {{ margin:0; padding:0; font-family: Verdana, sans-serif; color:#000; }}
  body {{
    background:
      radial-gradient(ellipse 90% 80% at 18% 14%, #ff9bc8 0%, transparent 62%),
      radial-gradient(ellipse 95% 85% at 84% 20%, #FFE49B 0%, transparent 62%),
      radial-gradient(ellipse 120% 100% at 50% 95%, #88E0B5 0%, transparent 62%),
      linear-gradient(135deg, #FF66AC 0%, #FFD66B 50%, #5FD2A0 100%);
    min-height: 100vh;
    padding: 32px 0 48px;
  }}
  .sheet {{ max-width: 760px; margin: 0 auto; padding: 0 16px; }}
  h1 {{
    text-align:center; font-size: 17pt; font-weight: 600;
    text-transform: lowercase; margin: 0 0 10px;
    text-shadow: 0 2px 4px rgba(255,255,255,0.4);
  }}
  .sub {{
    text-align:center; font-size: 10pt; opacity: 0.75;
    margin-bottom: 24px;
    text-shadow: 0 1px 2px rgba(255,255,255,0.4);
  }}
  .row {{ margin-bottom: 18px; }}
  .vlabel {{
    font-size: 10pt; font-weight: 600; margin-bottom: 6px;
    text-transform: lowercase;
  }}
  .composer {{
    background: rgba(255,255,255,0.22);
    backdrop-filter: blur(20px);
    border-radius: 999px;
    padding: 8px 16px 8px 8px;
    box-shadow: 0 6px 18px rgba(0,0,0,0.08);
    display:flex; align-items:center; gap: 6px;
  }}
  .icon-btn {{
    flex: 0 0 auto;
    width: 40px; height: 40px;
    border-radius: 999px;
    background: #000;
    border: 0;
    display:flex; align-items:center; justify-content:center;
    padding: 0;
    box-shadow: 0 4px 10px rgba(0,0,0,0.18);
  }}
  .icon-btn--target {{
    outline: 2px solid rgba(255,255,255,0.6);
    outline-offset: 3px;
  }}
  .textbox {{
    flex: 1;
    margin-left: 6px;
    padding: 8px 14px;
    color: rgba(0,0,0,0.55);
    font-size: 11pt;
  }}
  .chips {{ margin-top: 6px; display:flex; gap:4px; flex-wrap: wrap; padding-left: 4px; }}
  .chip {{
    display:inline-block; padding: 2px 7px;
    border-radius: 999px;
    font-size: 8pt; font-weight: 600;
    color:#000;
    border: 1px solid rgba(0,0,0,0.15);
    box-shadow: 0 1px 2px rgba(0,0,0,0.05);
  }}
</style></head><body>
  <div class="sheet">
    <h1>composer's 3rd button — audio post (record)</h1>
    <div class="sub">the highlighted (white-outlined) button is the one we're styling — 40×40 black circle with the audio-wave icon. paperclip + mic shown for context.</div>
    {"".join(variant_row(label, desc, tx, stops) for label, desc, tx, stops in GRADIENTS)}
  </div>
</body></html>"""


async def main():
    async with async_playwright() as pw:
        b = await pw.chromium.launch()
        ctx = await b.new_context(viewport={"width": 760, "height": 1100})
        p = await ctx.new_page()
        await p.set_content(HTML, wait_until="domcontentloaded")
        await p.wait_for_timeout(400)
        await p.screenshot(path="/tmp/audiowave_btn_variants.png", full_page=True)
        await ctx.close()
        await b.close()
    print("Wrote /tmp/audiowave_btn_variants.png")


if __name__ == "__main__":
    asyncio.run(main())
