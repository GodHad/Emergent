"""
Render side-by-side previews of the DAY and NIGHT palettes.

We render the EXACT background composition the app uses (per index.css
body::before stack: 3 radial washes on top of the 135° linear gradient),
plus a strip of the 3 composer button icons (paperclip, mic, audio-wave)
using the same per-theme SVG gradients.

Output:
  /tmp/theme_day.png
  /tmp/theme_night.png

This avoids running the full React app under Playwright, which crashes
this app's heavy canvas + CSS combination on the sandboxed Chromium.
"""
import asyncio
import os
import sys
from playwright.async_api import async_playwright

# === Palettes (must mirror /app/frontend/src/index.css) ===

PALETTES = {
    "day": {
        "bg1": "#FF66AC",
        "bg2": "#FFD66B",
        "bg3": "#5FD2A0",
        "bg1_light": "#ff9bc8",
        "bg2_light": "#FFE49B",
        "bg3_light": "#88E0B5",
        "c_icon_1": "#FF66AC",
        "c_icon_2": "#FFE049",
        "c_icon_3": "#3FE2A5",
    },
    "night": {
        "bg1": "#FF66AC",
        "bg2": "#A47BFF",
        "bg3": "#58AEFF",
        "bg1_light": "#ffb1d6",
        "bg2_light": "#c9b3ff",
        "bg3_light": "#9fd1ff",
        "c_icon_1": "#FF66AC",
        "c_icon_2": "#A47BFF",
        "c_icon_3": "#58AEFF",
    },
}


def build_html(theme: str) -> str:
    p = PALETTES[theme]
    label = theme.upper()
    return f"""<!doctype html>
<html><head><meta charset="utf-8"><style>
  :root {{
    --bg-1: {p['bg1']};
    --bg-2: {p['bg2']};
    --bg-3: {p['bg3']};
    --bg-1-light: {p['bg1_light']};
    --bg-2-light: {p['bg2_light']};
    --bg-3-light: {p['bg3_light']};
    --c-icon-1: {p['c_icon_1']};
    --c-icon-2: {p['c_icon_2']};
    --c-icon-3: {p['c_icon_3']};
    --bg-gradient: linear-gradient(135deg, var(--bg-1) 0%, var(--bg-2) 50%, var(--bg-3) 100%);
  }}
  html, body {{
    margin: 0; padding: 0; width: 100%; height: 100%;
    font-family: Verdana, sans-serif; color: #000;
  }}
  .stage {{
    position: relative;
    width: 390px; height: 800px;
    overflow: hidden;
    background:
      radial-gradient(ellipse 90% 80% at 18% 14%, var(--bg-1-light) 0%, transparent 62%),
      radial-gradient(ellipse 95% 85% at 84% 20%, var(--bg-2-light) 0%, transparent 62%),
      radial-gradient(ellipse 120% 100% at 50% 95%, var(--bg-3-light) 0%, transparent 62%),
      var(--bg-gradient);
  }}
  .label {{
    position: absolute; top: 32px; left: 0; right: 0;
    text-align: center;
    font-size: 32pt; font-weight: 700; letter-spacing: 0.06em;
    text-transform: lowercase;
    text-shadow: 0 2px 4px rgba(255,255,255,0.4);
  }}
  .sub {{
    position: absolute; top: 88px; left: 0; right: 0;
    text-align: center;
    font-size: 14pt; opacity: 0.7;
  }}
  .heart {{
    position: absolute; top: 200px; left: 50%; transform: translateX(-50%);
    width: 180px;
  }}
  .composer {{
    position: absolute; bottom: 36px; left: 16px; right: 16px;
    height: 56px;
    background: rgba(255,255,255,0.22);
    backdrop-filter: blur(20px);
    border-radius: 999px;
    display: flex; align-items: center; gap: 18px;
    padding: 0 20px;
  }}
  .icon-btn {{
    width: 28px; height: 28px;
    display: inline-flex; align-items: center; justify-content: center;
  }}
</style></head><body>
  <div class="stage">
    <div class="label">{label}</div>
    <div class="sub">background + composer + splash heart</div>

    <!-- splash heart, diagonal pink→mid→end -->
    <svg class="heart" viewBox="0 0 100 90" xmlns="http://www.w3.org/2000/svg">
      <defs>
        <linearGradient id="hg" x1="0%" y1="0%" x2="100%" y2="100%">
          <stop offset="0%" style="stop-color:var(--c-icon-1)" />
          <stop offset="50%" style="stop-color:var(--c-icon-2)" />
          <stop offset="100%" style="stop-color:var(--c-icon-3)" />
        </linearGradient>
      </defs>
      <path fill="url(#hg)" d="M50 88 L 8 46 C -2 30, 6 8, 26 6 C 38 5, 47 12, 50 24 C 53 12, 62 5, 74 6 C 94 8, 102 30, 92 46 L 50 88 Z"/>
    </svg>

    <div class="composer">
      <!-- paperclip (3-stop vertical) -->
      <span class="icon-btn"><svg width="24" height="24" viewBox="0 0 24 24">
        <defs><linearGradient id="g1" x1="0%" y1="0%" x2="0%" y2="100%">
          <stop offset="0%" style="stop-color:var(--c-icon-1)"/>
          <stop offset="50%" style="stop-color:var(--c-icon-2)"/>
          <stop offset="100%" style="stop-color:var(--c-icon-3)"/>
        </linearGradient></defs>
        <path fill="none" stroke="url(#g1)" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"
          d="M21.44 11.05 12.25 20.24a5.5 5.5 0 1 1-7.78-7.78l9.19-9.19a3.5 3.5 0 1 1 4.95 4.95L9.41 17.42a1.5 1.5 0 1 1-2.12-2.12l8.49-8.49"/>
      </svg></span>

      <!-- mic (6-stop swag rotate 135) -->
      <span class="icon-btn"><svg width="24" height="24" viewBox="0 0 24 24">
        <defs><linearGradient id="g2" gradientTransform="rotate(135)">
          <stop offset="0%"   style="stop-color:var(--c-icon-1)"/>
          <stop offset="20%"  style="stop-color:var(--c-icon-2)"/>
          <stop offset="40%"  style="stop-color:var(--c-icon-3)"/>
          <stop offset="60%"  style="stop-color:var(--c-icon-3)"/>
          <stop offset="80%"  style="stop-color:var(--c-icon-2)"/>
          <stop offset="100%" style="stop-color:var(--c-icon-3)"/>
        </linearGradient></defs>
        <path fill="url(#g2)" d="M12 14a3 3 0 0 0 3-3V6a3 3 0 1 0-6 0v5a3 3 0 0 0 3 3Z"/>
        <path fill="none" stroke="url(#g2)" stroke-width="2" stroke-linecap="round" d="M19 11a7 7 0 0 1-14 0M12 18v3M8 21h8"/>
      </svg></span>

      <!-- audio wave (6-stop swag diagonal) -->
      <span class="icon-btn"><svg width="24" height="24" viewBox="0 0 24 24">
        <defs><linearGradient id="g3" x1="0%" y1="0%" x2="100%" y2="100%">
          <stop offset="0%"   style="stop-color:var(--c-icon-1)"/>
          <stop offset="20%"  style="stop-color:var(--c-icon-2)"/>
          <stop offset="40%"  style="stop-color:var(--c-icon-3)"/>
          <stop offset="60%"  style="stop-color:var(--c-icon-3)"/>
          <stop offset="80%"  style="stop-color:var(--c-icon-2)"/>
          <stop offset="100%" style="stop-color:var(--c-icon-3)"/>
        </linearGradient></defs>
        <g fill="url(#g3)">
          <rect x="2" y="10" width="2.6" height="4" rx="1.3"/>
          <rect x="6.5" y="7" width="2.6" height="10" rx="1.3"/>
          <rect x="11" y="3" width="2.6" height="18" rx="1.3"/>
          <rect x="15.5" y="6" width="2.6" height="12" rx="1.3"/>
          <rect x="20" y="9" width="2.6" height="6" rx="1.3"/>
        </g>
      </svg></span>

      <span style="flex:1"></span>

      <!-- send heart (same diagonal as splash) -->
      <span class="icon-btn"><svg width="26" height="26" viewBox="0 0 100 90">
        <defs><linearGradient id="g4" x1="0%" y1="0%" x2="100%" y2="100%">
          <stop offset="0%" style="stop-color:var(--c-icon-1)"/>
          <stop offset="50%" style="stop-color:var(--c-icon-2)"/>
          <stop offset="100%" style="stop-color:var(--c-icon-3)"/>
        </linearGradient></defs>
        <path fill="url(#g4)" d="M50 88 L 8 46 C -2 30, 6 8, 26 6 C 38 5, 47 12, 50 24 C 53 12, 62 5, 74 6 C 94 8, 102 30, 92 46 L 50 88 Z"/>
      </svg></span>
    </div>
  </div>
</body></html>"""


async def main():
    async with async_playwright() as pw:
        browser = await pw.chromium.launch()
        for theme in ("day", "night"):
            ctx = await browser.new_context(viewport={"width": 390, "height": 800})
            page = await ctx.new_page()
            await page.set_content(build_html(theme), wait_until="domcontentloaded")
            await page.wait_for_timeout(300)
            out = f"/tmp/theme_{theme}.png"
            await page.screenshot(path=out, full_page=False, omit_background=False)
            await ctx.close()
            print(f"Wrote {out}")
        await browser.close()


if __name__ == "__main__":
    asyncio.run(main())
