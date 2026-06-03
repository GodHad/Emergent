"""Preview the new splash screen heart (night radial gradient, always)."""
import asyncio
from playwright.async_api import async_playwright

HTML = """<!doctype html>
<html><head><meta charset="utf-8"><style>
  html, body { margin:0; padding:0; height:100%; }
  body {
    background: linear-gradient(180deg, #ffffff 0%, #f5f5f5 100%);
    display: flex; align-items: center; justify-content: center;
    font-family: Verdana, sans-serif;
  }
  .stage {
    width: 390px; height: 600px;
    background: #ffffff;
    border-radius: 36px;
    box-shadow: 0 30px 60px rgba(0,0,0,0.12);
    position: relative; overflow: hidden;
    display: flex; flex-direction: column; align-items: center; justify-content: center;
  }
  .heart { width: 60%; height: auto; filter: drop-shadow(0 14px 32px rgba(0,0,0,0.18)); }
  .credits { position: absolute; bottom: 36px; left: 0; right: 0; text-align: center; font-size: 11pt; opacity: 0.7; line-height: 1.6; }
  .label { position: absolute; top: 24px; left: 0; right: 0; text-align: center; font-size: 11pt; opacity: 0.5; }
</style></head><body>
  <div class="stage">
    <div class="label">splash screen preview · night radial gradient (always)</div>
    <svg class="heart" viewBox="0 0 100 90" xmlns="http://www.w3.org/2000/svg">
      <defs>
        <radialGradient id="hg" cx="40%" cy="35%" r="75%" fx="40%" fy="35%">
          <stop offset="0%"   stop-color="#FF66AC" />
          <stop offset="50%"  stop-color="#A47BFF" />
          <stop offset="100%" stop-color="#58AEFF" />
        </radialGradient>
      </defs>
      <path fill="url(#hg)" d="M50 88 L 8 46 C -2 30, 6 8, 26 6 C 38 5, 47 12, 50 24 C 53 12, 62 5, 74 6 C 94 8, 102 30, 92 46 L 50 88 Z"/>
    </svg>
    <div class="credits">for danya · designed entirely by me using emergent ai<br>2026</div>
  </div>
</body></html>"""


async def main():
    async with async_playwright() as pw:
        b = await pw.chromium.launch()
        ctx = await b.new_context(viewport={"width": 480, "height": 720})
        p = await ctx.new_page()
        await p.set_content(HTML, wait_until="domcontentloaded")
        await p.wait_for_timeout(300)
        await p.screenshot(path="/tmp/splash_night_radial.png")
        await ctx.close()
        await b.close()
    print("Wrote /tmp/splash_night_radial.png")


if __name__ == "__main__":
    asyncio.run(main())
