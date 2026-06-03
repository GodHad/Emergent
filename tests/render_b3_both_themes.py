"""Render the final audio-post button (B3 pink-loop swag) in BOTH palettes."""
import asyncio
from playwright.async_api import async_playwright

PALETTES = {
    "day": ("DAY · pink → yellow → mint",
            ("#FF66AC", "#FFE049", "#3FE2A5"),
            ("#ff9bc8", "#FFE49B", "#88E0B5"),
            ("#FF66AC", "#FFD66B", "#5FD2A0")),
    "night": ("NIGHT · pink → purple → blue",
              ("#FF66AC", "#A47BFF", "#58AEFF"),
              ("#ffb1d6", "#c9b3ff", "#9fd1ff"),
              ("#FF66AC", "#A47BFF", "#58AEFF")),
}


def frame(palette_name):
    label, (i1, i2, i3), (l1, l2, l3), (b1, b2, b3) = PALETTES[palette_name]
    return f"""
    <div class="frame" style="
      --c-icon-1:{i1}; --c-icon-2:{i2}; --c-icon-3:{i3};
      --bg-1-light:{l1}; --bg-2-light:{l2}; --bg-3-light:{l3};
      --bg-1:{b1}; --bg-2:{b2}; --bg-3:{b3};
    ">
      <div class="label">{label}</div>
      <div class="composer">
        <!-- paperclip -->
        <button class="icon-btn">
          <svg width="20" height="20" viewBox="0 0 24 24">
            <defs>
              <linearGradient id="pc-{palette_name}" x1="0%" y1="0%" x2="0%" y2="100%">
                <stop offset="0%"   style="stop-color:var(--c-icon-1)"/>
                <stop offset="50%"  style="stop-color:var(--c-icon-2)"/>
                <stop offset="100%" style="stop-color:var(--c-icon-3)"/>
              </linearGradient>
            </defs>
            <path fill="none" stroke="url(#pc-{palette_name})" stroke-width="2"
                  stroke-linecap="round" stroke-linejoin="round"
                  d="M21.44 11.05 12.25 20.24a5.5 5.5 0 1 1-7.78-7.78l9.19-9.19
                     a3.5 3.5 0 1 1 4.95 4.95L9.41 17.42a1.5 1.5 0 1 1-2.12-2.12l8.49-8.49"/>
          </svg>
        </button>
        <!-- mic (still SwagStops mint replacement) -->
        <button class="icon-btn">
          <svg width="18" height="18" viewBox="0 0 24 24">
            <defs>
              <linearGradient id="mc-{palette_name}" gradientTransform="rotate(135)">
                <stop offset="0%"   style="stop-color:var(--c-icon-1)"/>
                <stop offset="20%"  style="stop-color:var(--c-icon-2)"/>
                <stop offset="40%"  style="stop-color:var(--c-icon-3)"/>
                <stop offset="60%"  style="stop-color:var(--c-icon-3)"/>
                <stop offset="80%"  style="stop-color:var(--c-icon-2)"/>
                <stop offset="100%" style="stop-color:var(--c-icon-3)"/>
              </linearGradient>
            </defs>
            <path fill="url(#mc-{palette_name})" d="M12 14a3 3 0 0 0 3-3V6a3 3 0 1 0-6 0v5a3 3 0 0 0 3 3Z"/>
            <path fill="none" stroke="url(#mc-{palette_name})" stroke-width="2" stroke-linecap="round"
                  d="M19 11a7 7 0 0 1-14 0M12 18v3M8 21h8"/>
          </svg>
        </button>
        <!-- audio-wave (B3 pink loop) -->
        <button class="icon-btn icon-btn--target">
          <svg width="20" height="20" viewBox="0 0 24 24">
            <defs>
              <linearGradient id="aw-{palette_name}" x1="0%" y1="0%" x2="100%" y2="100%">
                <stop offset="0%"   style="stop-color:var(--c-icon-1)"/>
                <stop offset="20%"  style="stop-color:var(--c-icon-2)"/>
                <stop offset="40%"  style="stop-color:var(--c-icon-3)"/>
                <stop offset="60%"  style="stop-color:var(--c-icon-1)"/>
                <stop offset="80%"  style="stop-color:var(--c-icon-2)"/>
                <stop offset="100%" style="stop-color:var(--c-icon-3)"/>
              </linearGradient>
            </defs>
            <g fill="url(#aw-{palette_name})">
              <rect x="2"    y="10" width="2.6" height="4"  rx="1.3"/>
              <rect x="6.5"  y="7"  width="2.6" height="10" rx="1.3"/>
              <rect x="11"   y="3"  width="2.6" height="18" rx="1.3"/>
              <rect x="15.5" y="6"  width="2.6" height="12" rx="1.3"/>
              <rect x="20"   y="9"  width="2.6" height="6"  rx="1.3"/>
            </g>
          </svg>
        </button>
        <div class="textbox">say something…</div>
      </div>
    </div>"""


HTML = f"""<!doctype html>
<html><head><meta charset="utf-8"><style>
  html, body {{ margin:0; padding:0; font-family: Verdana, sans-serif; }}
  body {{ background:#222; padding: 32px 16px;
          display:flex; flex-direction:column; gap:24px; align-items:center; }}
  .frame {{
    width: 480px; padding: 24px;
    border-radius: 28px;
    background:
      radial-gradient(ellipse 90% 80% at 18% 14%, var(--bg-1-light) 0%, transparent 62%),
      radial-gradient(ellipse 95% 85% at 84% 20%, var(--bg-2-light) 0%, transparent 62%),
      radial-gradient(ellipse 120% 100% at 50% 95%, var(--bg-3-light) 0%, transparent 62%),
      linear-gradient(135deg, var(--bg-1) 0%, var(--bg-2) 50%, var(--bg-3) 100%);
    box-shadow: 0 20px 40px rgba(0,0,0,0.3);
  }}
  .label {{
    text-align:center; font-size: 12pt; font-weight: 600;
    text-transform: lowercase; letter-spacing: 0.04em;
    margin-bottom: 16px;
    text-shadow: 0 2px 4px rgba(255,255,255,0.4);
  }}
  .composer {{
    background: rgba(255,255,255,0.22);
    backdrop-filter: blur(20px);
    border-radius: 999px;
    padding: 8px 16px 8px 8px;
    display:flex; align-items:center; gap: 6px;
  }}
  .icon-btn {{
    flex: 0 0 auto;
    width: 40px; height: 40px;
    border-radius: 999px;
    background: #000; border: 0;
    display:flex; align-items:center; justify-content:center;
    padding: 0;
    box-shadow: 0 4px 10px rgba(0,0,0,0.18);
  }}
  .icon-btn--target {{
    outline: 2px solid rgba(255,255,255,0.7);
    outline-offset: 3px;
  }}
  .textbox {{ flex:1; margin-left: 6px; padding: 8px 14px;
              color: rgba(0,0,0,0.55); font-size: 11pt; }}
</style></head><body>
  {frame('day')}
  {frame('night')}
</body></html>"""


async def main():
    async with async_playwright() as pw:
        b = await pw.chromium.launch()
        ctx = await b.new_context(viewport={"width": 540, "height": 480})
        p = await ctx.new_page()
        await p.set_content(HTML, wait_until="domcontentloaded")
        await p.wait_for_timeout(400)
        await p.screenshot(path="/tmp/audiowave_b3_both.png", full_page=True)
        await ctx.close()
        await b.close()
    print("Wrote /tmp/audiowave_b3_both.png")


if __name__ == "__main__":
    asyncio.run(main())
