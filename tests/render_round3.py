"""
Render two preview shots so the user can verify before redeploying:

1) /tmp/splash_restored.png — the restored "previous" splash:
     · black background
     · linear diagonal pink → purple → blue gradient on the geometric heart
     · credits text in white

2) /tmp/audio_button_v4.png — the audio bubble (translucent white pill on
   the day-palette background) with the play button + waveform both using
   the V4 4-stop horizontal gradient (pink → peach → yellow → mint).
"""
import asyncio
from playwright.async_api import async_playwright

SPLASH_HTML = """<!doctype html>
<html><head><meta charset="utf-8"><style>
  html, body { margin:0; padding:0; height:100%; }
  body { display:flex; align-items:center; justify-content:center;
         background:#222; font-family: Verdana, sans-serif; }
  .frame {
    width: 390px; height: 720px;
    background: #000; color: #fff;
    border-radius: 36px;
    position: relative; overflow: hidden;
    box-shadow: 0 30px 60px rgba(0,0,0,0.35);
  }
  .heart {
    position:absolute; top: 38%; left: 50%; transform: translateX(-50%);
    width: 42%;
  }
  .credits {
    position:absolute; bottom: 4%; left:0; right:0;
    text-align:center; font-size: 11pt; line-height: 1.55; color:#fff;
  }
  .gap { height: 12px; }
</style></head><body>
  <div class="frame">
    <svg class="heart" viewBox="0 0 100 90" xmlns="http://www.w3.org/2000/svg">
      <defs>
        <linearGradient id="hg" x1="0%" y1="0%" x2="100%" y2="100%">
          <stop offset="0%"   stop-color="#ff7fb8"/>
          <stop offset="50%"  stop-color="#b695ff"/>
          <stop offset="100%" stop-color="#7fbdff"/>
        </linearGradient>
      </defs>
      <path fill="url(#hg)" d="M50 88 L 8 46 C -2 30, 6 8, 26 6 C 38 5, 47 12, 50 24 C 53 12, 62 5, 74 6 C 94 8, 102 30, 92 46 L 50 88 Z"/>
    </svg>
    <div class="credits">
      <div>for danya</div>
      <div>designed entirely by me using emergent ai</div>
      <div class="gap"></div>
      <div>для дани</div>
      <div>разработано мной полностью на emergent ai</div>
      <div class="gap"></div>
      <div>2026</div>
    </div>
  </div>
</body></html>"""


AUDIO_HTML = """<!doctype html>
<html><head><meta charset="utf-8"><style>
  html, body { margin:0; padding:0; height:100%; }
  body {
    background:
      radial-gradient(ellipse 90% 80% at 18% 14%, #ff9bc8 0%, transparent 62%),
      radial-gradient(ellipse 95% 85% at 84% 20%, #FFE49B 0%, transparent 62%),
      radial-gradient(ellipse 120% 100% at 50% 95%, #88E0B5 0%, transparent 62%),
      linear-gradient(135deg, #FF66AC 0%, #FFD66B 50%, #5FD2A0 100%);
    min-height: 100vh;
    font-family: Verdana, sans-serif; color:#000;
    display:flex; align-items:center; justify-content:center;
    padding: 40px 24px;
  }
  .bubble {
    background: rgba(255,255,255,0.5);
    backdrop-filter: blur(6px);
    border-radius: 22px;
    padding: 14px 18px;
    box-shadow: 0 8px 22px rgba(0,0,0,0.1);
    display:flex; align-items:center; gap:14px;
    max-width: 360px;
  }
  .play-btn {
    width: 36px; height: 36px;
    border-radius: 999px;
    background: rgba(255,255,255,0.65);
    display:flex; align-items:center; justify-content:center;
    box-shadow: 0 2px 6px rgba(0,0,0,0.06);
  }
  .dur { font-size: 11pt; opacity: 0.7; }
  .label {
    position: absolute; top: 18px; left: 0; right: 0;
    text-align: center; font-size: 10pt; opacity: 0.7;
    text-shadow: 0 1px 2px rgba(255,255,255,0.4);
  }
</style></head><body>
  <div class="label">audio bubble — v4 gradient on play button + waveform (locked)</div>
  <div class="bubble">
    <div class="play-btn">
      <svg width="20" height="20" viewBox="0 0 24 24">
        <defs>
          <linearGradient id="pg" gradientTransform="rotate(0)">
            <stop offset="0%"   stop-color="#FF85C0"/>
            <stop offset="35%"  stop-color="#FFC4A8"/>
            <stop offset="70%"  stop-color="#FFE49B"/>
            <stop offset="100%" stop-color="#88E0B5"/>
          </linearGradient>
        </defs>
        <path fill="url(#pg)" d="M7 5v14l12-7z"/>
      </svg>
    </div>
    <svg width="240" height="28" viewBox="0 0 240 28">
      <defs>
        <linearGradient id="wg" gradientTransform="rotate(0)">
          <stop offset="0%"   stop-color="#FF85C0"/>
          <stop offset="35%"  stop-color="#FFC4A8"/>
          <stop offset="70%"  stop-color="#FFE49B"/>
          <stop offset="100%" stop-color="#88E0B5"/>
        </linearGradient>
      </defs>"""

# generate waveform bars
import math
heights = []
bars = 36
for i in range(bars):
    a = abs(math.sin(i * 0.35 + 1.1))
    b = abs(math.sin(i * 0.92 + 0.3)) * 0.6
    c = abs(math.sin(i * 0.18 + 2.2)) * 0.3
    heights.append(0.3 + a * 0.55 + b * 0.2 + c * 0.15)
width_px = 240
height_px = 28
barW = width_px / bars - 1
rects = ""
for i, h in enumerate(heights):
    x = i * (barW + 1) + 0.5
    bh = max(2, h * height_px)
    y = (height_px - bh) / 2
    rects += (
        f'<rect x="{x:.2f}" y="{y:.2f}" '
        f'width="{max(1.2, barW):.2f}" height="{bh:.2f}" '
        f'rx="1.2" fill="url(#wg)" opacity="0.95"/>'
    )

AUDIO_HTML += rects + """
    </svg>
    <div class="dur">0:08</div>
  </div>
</body></html>"""


async def render(html, path, vp=(480, 720)):
    async with async_playwright() as pw:
        b = await pw.chromium.launch()
        ctx = await b.new_context(viewport={"width": vp[0], "height": vp[1]})
        p = await ctx.new_page()
        await p.set_content(html, wait_until="domcontentloaded")
        await p.wait_for_timeout(300)
        await p.screenshot(path=path)
        await ctx.close()
        await b.close()


async def main():
    await render(SPLASH_HTML, "/tmp/splash_restored.png", vp=(480, 800))
    await render(AUDIO_HTML, "/tmp/audio_button_v4.png", vp=(480, 360))
    print("Wrote /tmp/splash_restored.png and /tmp/audio_button_v4.png")


if __name__ == "__main__":
    asyncio.run(main())
