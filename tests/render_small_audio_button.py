"""
Render the small audio-post play button in its REAL context: a 40×40 black
circle floating inside a translucent-white chat bubble with the waveform
on the right, against the day-palette background.

Two grids:

  Section 1 — Gradient variants (with the real black circle):
    B1 — d9dad6d  pink → yellow → light mint (3-stop diagonal)
    B2 — 8ab374b  pink → yellow → deeper mint (3-stop diagonal)
    B3 — 2b49581  vivid 6-stop swag w/ pink loop (diagonal)
    B4 — a5bcf73  vivid 6-stop swag w/ mint replacing pink (diagonal)
    B5 — CURRENT V4 4-stop horizontal (matches the waveform)

  Section 2 — Button-styling alternatives (locked to B5/V4 gradient):
    S1 — current: black circle + gradient icon
    S2 — solid B5 gradient circle + white icon
    S3 — white circle + B5 gradient icon
    S4 — translucent white frosted circle + B5 gradient icon
    S5 — gradient ring (outlined) + B5 gradient icon
    S6 — no circle (floating B5 icon)

Output: /tmp/small_audio_button.png
"""
import asyncio
import math
from playwright.async_api import async_playwright

# -----------------------------------------------------------------------------
# Waveform bars (locked to V4 = matches B5)
# -----------------------------------------------------------------------------
def wave_svg(width=200, height=22):
    bars = 28
    heights = []
    for i in range(bars):
        a = abs(math.sin(i * 0.4 + 1.1))
        b = abs(math.sin(i * 0.95 + 0.3)) * 0.5
        heights.append(0.3 + a * 0.55 + b * 0.15)
    barW = width / bars - 1
    rects = ""
    for i, h in enumerate(heights):
        x = i * (barW + 1) + 0.5
        bh = max(2, h * height)
        y = (height - bh) / 2
        rects += (
            f'<rect x="{x:.2f}" y="{y:.2f}" '
            f'width="{max(1.2, barW):.2f}" height="{bh:.2f}" '
            f'rx="1.1" fill="url(#wave-grad)"/>'
        )
    return f"""
    <svg width="{width}" height="{height}" viewBox="0 0 {width} {height}">
      <defs>
        <linearGradient id="wave-grad" gradientTransform="rotate(0)">
          <stop offset="0%"   stop-color="#FF85C0"/>
          <stop offset="35%"  stop-color="#FFC4A8"/>
          <stop offset="70%"  stop-color="#FFE49B"/>
          <stop offset="100%" stop-color="#88E0B5"/>
        </linearGradient>
      </defs>
      {rects}
    </svg>"""


# -----------------------------------------------------------------------------
# Section 1 — Gradient variants on real black circle
# -----------------------------------------------------------------------------
GRADIENTS = [
    ("B1", "Jun 3 d9dad6d — 3-stop diagonal, lighter mint",
     "rotate(135)",
     [("0%", "#FF85C0"), ("50%", "#FFE49B"), ("100%", "#A8E6CF")]),
    ("B2", "Jun 3 8ab374b — 3-stop diagonal, deeper mint",
     "rotate(135)",
     [("0%", "#FF85C0"), ("50%", "#FFE49B"), ("100%", "#88E0B5")]),
    ("B3", "Jun 3 2b49581 — vivid 6-stop swag w/ pink loop",
     "rotate(135)",
     [("0%", "#FF66AC"), ("20%", "#FFE049"), ("40%", "#3FE2A5"),
      ("60%", "#FF66AC"), ("80%", "#FFE049"), ("100%", "#3FE2A5")]),
    ("B4", "Jun 3 a5bcf73 — vivid 6-stop swag, mint replaces pink",
     "rotate(135)",
     [("0%", "#FF66AC"), ("20%", "#FFE049"), ("40%", "#3FE2A5"),
      ("60%", "#3FE2A5"), ("80%", "#FFE049"), ("100%", "#3FE2A5")]),
    ("B5", "CURRENT V4 — 4-stop horizontal (matches waveform)",
     "rotate(0)",
     [("0%", "#FF85C0"), ("35%", "#FFC4A8"),
      ("70%", "#FFE49B"), ("100%", "#88E0B5")]),
]


def play_btn_real(uid, transform, stops):
    """40×40 BLACK circle with gradient-filled play icon — the actual app button."""
    stop_html = "".join(f'<stop offset="{o}" stop-color="{c}"/>' for o, c in stops)
    return f"""
    <button class="abtn-black">
      <svg width="18" height="18" viewBox="0 0 24 24">
        <defs>
          <linearGradient id="{uid}" gradientTransform="{transform}">{stop_html}</linearGradient>
        </defs>
        <path fill="url(#{uid})" d="M7 5v14l12-7z"/>
      </svg>
    </button>"""


def bubble(button_html):
    return f"""
    <div class="bubble">
      {button_html}
      {wave_svg(220, 22)}
      <span class="dur">0:08</span>
    </div>"""


# -----------------------------------------------------------------------------
# Section 2 — Styling alternatives (all use B5/V4 gradient)
# -----------------------------------------------------------------------------
V4_STOPS_HTML = """
  <stop offset="0%"   stop-color="#FF85C0"/>
  <stop offset="35%"  stop-color="#FFC4A8"/>
  <stop offset="70%"  stop-color="#FFE49B"/>
  <stop offset="100%" stop-color="#88E0B5"/>
"""


def style_variants():
    """Six different button styling treatments, all carrying the V4 gradient."""
    return [
        # S1 — current: black circle + gradient icon
        ("S1", "current — black circle + gradient icon", f"""
          <button class="abtn-black">
            <svg width="18" height="18" viewBox="0 0 24 24">
              <defs><linearGradient id="s1" gradientTransform="rotate(0)">{V4_STOPS_HTML}</linearGradient></defs>
              <path fill="url(#s1)" d="M7 5v14l12-7z"/>
            </svg>
          </button>"""),
        # S2 — solid gradient circle + white icon
        ("S2", "solid V4-gradient circle + white icon", f"""
          <button class="abtn-grad" style="background: linear-gradient(0deg, #88E0B5 0%, #FFE49B 30%, #FFC4A8 65%, #FF85C0 100%);">
            <svg width="18" height="18" viewBox="0 0 24 24">
              <path fill="#ffffff" d="M7 5v14l12-7z"/>
            </svg>
          </button>"""),
        # S3 — white circle + gradient icon
        ("S3", "solid white circle + gradient icon", f"""
          <button class="abtn-white">
            <svg width="18" height="18" viewBox="0 0 24 24">
              <defs><linearGradient id="s3" gradientTransform="rotate(0)">{V4_STOPS_HTML}</linearGradient></defs>
              <path fill="url(#s3)" d="M7 5v14l12-7z"/>
            </svg>
          </button>"""),
        # S4 — translucent frosted white + gradient icon
        ("S4", "frosted translucent white + gradient icon", f"""
          <button class="abtn-frost">
            <svg width="18" height="18" viewBox="0 0 24 24">
              <defs><linearGradient id="s4" gradientTransform="rotate(0)">{V4_STOPS_HTML}</linearGradient></defs>
              <path fill="url(#s4)" d="M7 5v14l12-7z"/>
            </svg>
          </button>"""),
        # S5 — outlined gradient ring + gradient icon
        ("S5", "outlined gradient ring + gradient icon", f"""
          <button class="abtn-ring">
            <svg width="40" height="40" viewBox="0 0 40 40" style="position:absolute; inset:0;">
              <defs><linearGradient id="s5r" gradientTransform="rotate(135)">{V4_STOPS_HTML}</linearGradient></defs>
              <circle cx="20" cy="20" r="18" fill="none" stroke="url(#s5r)" stroke-width="2.5"/>
            </svg>
            <svg width="18" height="18" viewBox="0 0 24 24" style="position:relative;">
              <defs><linearGradient id="s5i" gradientTransform="rotate(0)">{V4_STOPS_HTML}</linearGradient></defs>
              <path fill="url(#s5i)" d="M7 5v14l12-7z"/>
            </svg>
          </button>"""),
        # S6 — no circle, just floating gradient icon
        ("S6", "no circle — floating gradient icon only", f"""
          <button class="abtn-bare">
            <svg width="22" height="22" viewBox="0 0 24 24">
              <defs><linearGradient id="s6" gradientTransform="rotate(0)">{V4_STOPS_HTML}</linearGradient></defs>
              <path fill="url(#s6)" d="M7 5v14l12-7z"/>
            </svg>
          </button>"""),
    ]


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
    padding: 32px 0 64px;
  }}
  .sheet {{ max-width: 720px; margin: 0 auto; padding: 0 16px; }}
  h1 {{
    text-align:center; font-size: 17pt; font-weight: 600;
    text-transform: lowercase; margin: 0 0 20px;
    text-shadow: 0 2px 4px rgba(255,255,255,0.4);
  }}
  h2 {{
    font-size: 12pt; font-weight: 600; text-transform: lowercase;
    margin: 28px 0 12px; opacity: 0.85;
  }}
  .row {{ margin-bottom: 20px; }}
  .vlabel {{
    font-size: 10pt; font-weight: 600; margin-bottom: 6px;
    text-transform: lowercase;
  }}
  .bubble {{
    background: rgba(255,255,255,0.5);
    backdrop-filter: blur(6px);
    border-radius: 22px;
    padding: 10px 14px 10px 10px;
    box-shadow: 0 6px 18px rgba(0,0,0,0.1);
    display:flex; align-items:center; gap: 10px;
    width: fit-content;
  }}
  .dur {{ font-size: 13px; opacity: 0.7; font-variant-numeric: tabular-nums; }}

  /* Button base */
  .abtn-black, .abtn-grad, .abtn-white, .abtn-frost, .abtn-ring, .abtn-bare {{
    flex: 0 0 auto;
    width: 40px; height: 40px;
    border-radius: 999px;
    border: 0;
    display:flex; align-items:center; justify-content:center;
    padding: 0;
    box-shadow: 0 4px 10px rgba(0,0,0,0.18);
    cursor: pointer;
  }}
  .abtn-black {{ background: #000; }}
  .abtn-grad  {{ /* gradient set inline */ }}
  .abtn-white {{ background: #fff; }}
  .abtn-frost {{ background: rgba(255,255,255,0.65); backdrop-filter: blur(10px); border: 1px solid rgba(255,255,255,0.7); }}
  .abtn-ring  {{ background: rgba(255,255,255,0.0); position: relative; box-shadow: none; }}
  .abtn-bare  {{ background: rgba(255,255,255,0.0); box-shadow: none; }}
</style></head><body>
  <div class="sheet">
    <h1>small audio post button — options</h1>

    <h2>section 1 · gradient variants (real black circle)</h2>
    {"".join(
        f'<section class="row"><div class="vlabel">{label} — {desc}</div>{bubble(play_btn_real("g"+label, tx, stops))}</section>'
        for label, desc, tx, stops in GRADIENTS
    )}

    <h2>section 2 · button style alternatives (b5 gradient locked)</h2>
    {"".join(
        f'<section class="row"><div class="vlabel">{label} — {desc}</div>{bubble(html)}</section>'
        for label, desc, html in style_variants()
    )}
  </div>
</body></html>"""


async def main():
    async with async_playwright() as pw:
        b = await pw.chromium.launch()
        ctx = await b.new_context(viewport={"width": 720, "height": 1500})
        p = await ctx.new_page()
        await p.set_content(HTML, wait_until="domcontentloaded")
        await p.wait_for_timeout(400)
        await p.screenshot(path="/tmp/small_audio_button.png", full_page=True)
        await ctx.close()
        await b.close()
    print("Wrote /tmp/small_audio_button.png")


if __name__ == "__main__":
    asyncio.run(main())
