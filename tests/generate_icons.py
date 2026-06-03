"""Render the icon-source.html at multiple sizes for BOTH palettes.

Day icons (default, used by the live manifest):
  /app/frontend/public/icon-192.png
  /app/frontend/public/icon-512.png
  /app/frontend/public/icon-1024.png
  /app/frontend/public/apple-touch-icon.png

Night icons (alternate palette, for future builds / Android):
  /app/frontend/public/icon-192-night.png
  /app/frontend/public/icon-512-night.png
  /app/frontend/public/icon-1024-night.png
  /app/frontend/public/apple-touch-icon-night.png

NOTE: iOS Home Screen icons are baked in at "Add to Home Screen" time and
do not refresh dynamically. The Night PNG set is generated for completeness
and for future static builds; it does NOT swap automatically on the iOS
PWA at 19:00.
"""
import asyncio
from playwright.async_api import async_playwright

BASE = "https://one-way-posts.preview.emergentagent.com/icon-source.html"

DAY_SIZES = [
    (192, "/app/frontend/public/icon-192.png"),
    (512, "/app/frontend/public/icon-512.png"),
    (180, "/app/frontend/public/apple-touch-icon.png"),
    (1024, "/app/frontend/public/icon-1024.png"),
]

NIGHT_SIZES = [
    (192, "/app/frontend/public/icon-192-night.png"),
    (512, "/app/frontend/public/icon-512-night.png"),
    (180, "/app/frontend/public/apple-touch-icon-night.png"),
    (1024, "/app/frontend/public/icon-1024-night.png"),
]


async def render_set(browser, url: str, sizes):
    for size, path in sizes:
        ctx = await browser.new_context(viewport={"width": size, "height": size})
        page = await ctx.new_page()
        await page.goto(url, wait_until="domcontentloaded")
        await page.wait_for_timeout(800)
        await page.screenshot(path=path, full_page=False, omit_background=False)
        await ctx.close()
        print(f"Saved {size}x{size} -> {path}")


async def main():
    async with async_playwright() as pw:
        browser = await pw.chromium.launch()
        await render_set(browser, f"{BASE}?theme=day", DAY_SIZES)
        await render_set(browser, f"{BASE}?theme=night", NIGHT_SIZES)
        await browser.close()


asyncio.run(main())
