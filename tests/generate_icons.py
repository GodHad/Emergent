"""Render the icon-source.html at multiple sizes and save PNGs."""
import asyncio
from playwright.async_api import async_playwright

URL = "https://one-way-posts.preview.emergentagent.com/icon-source.html"

SIZES = [
    (192, "/app/frontend/public/icon-192.png"),
    (512, "/app/frontend/public/icon-512.png"),
    (180, "/app/frontend/public/apple-touch-icon.png"),
    (1024, "/app/frontend/public/icon-1024.png"),
]


async def main():
    async with async_playwright() as pw:
        browser = await pw.chromium.launch()
        for size, path in SIZES:
            ctx = await browser.new_context(viewport={"width": size, "height": size})
            page = await ctx.new_page()
            await page.goto(URL, wait_until="domcontentloaded")
            await page.wait_for_timeout(800)
            await page.screenshot(path=path, full_page=False, omit_background=False)
            await ctx.close()
            print(f"Saved {size}x{size} -> {path}")
        await browser.close()


asyncio.run(main())
