"""Render final splash: H5 apple-style heart + new position."""
import asyncio
from playwright.async_api import async_playwright

HTML = """<!doctype html>
<html><head><meta charset="utf-8"><style>
  html,body{margin:0;padding:0;height:100%}
  body{display:flex;align-items:center;justify-content:center;background:#222;font-family:Verdana,sans-serif}
  .f{width:390px;height:800px;background:#000;color:#fff;border-radius:36px;position:relative;overflow:hidden;box-shadow:0 30px 60px rgba(0,0,0,0.4)}
  .t{position:absolute;top:calc(6vh + 2cm);left:0;right:0;color:#fff;font-size:clamp(28px,7vw,56px);font-weight:400;letter-spacing:-0.02em;line-height:1.1;white-space:nowrap;text-align:center}
  .h{position:absolute;top:calc(18% + 3cm);left:50%;transform:translateX(-50%);width:clamp(220px,78vw,380px);height:auto;display:block}
  .c{position:absolute;bottom:4vh;left:0;right:0;text-align:center;font-size:11pt;line-height:1.55;color:#fff}
  .g{height:12px}
</style></head><body>
  <div class="f">
    <div class="t">danya &amp; rachel</div>
    <svg class="h" viewBox="0 0 100 90" xmlns="http://www.w3.org/2000/svg">
      <defs><linearGradient id="g" x1="0%" y1="0%" x2="100%" y2="100%">
        <stop offset="0%" stop-color="#ff7fb8"/><stop offset="50%" stop-color="#b695ff"/><stop offset="100%" stop-color="#7fbdff"/>
      </linearGradient></defs>
      <path fill="url(#g)" d="M50 88 C 20 70, 4 52, 4 30 C 4 14, 16 6, 28 6 C 40 6, 48 14, 50 24 C 52 14, 60 6, 72 6 C 84 6, 96 14, 96 30 C 96 52, 80 70, 50 88 Z"/>
    </svg>
    <div class="c">
      <div>for danya</div><div>designed entirely by me using emergent ai</div>
      <div class="g"></div>
      <div>для дани</div><div>разработано мной полностью на emergent ai</div>
      <div class="g"></div>
      <div>2026</div>
    </div>
  </div>
</body></html>"""


async def main():
    async with async_playwright() as pw:
        b = await pw.chromium.launch()
        ctx = await b.new_context(viewport={"width": 480, "height": 880})
        p = await ctx.new_page()
        await p.set_content(HTML, wait_until="domcontentloaded")
        await p.wait_for_timeout(300)
        await p.screenshot(path="/tmp/splash_h5.png")
        await ctx.close(); await b.close()
    print("done")


asyncio.run(main())
