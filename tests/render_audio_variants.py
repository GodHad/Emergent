"""
Render a comparison sheet of all historical Waveform (audio-bubble) gradient
variants found in git history, against a Day-palette background bubble so
the user can choose which one to keep.

Output: /tmp/audio_variants.png and /app/frontend/public/_preview/audio_variants.png
"""
import asyncio
from playwright.async_api import async_playwright

# (label, gradient direction transform, [(offset, color), ...])
VARIANTS = [
    (
        "V1 — May 31 (very pale pastel)",
        "rotate(0)",
        [("0%", "#FFD6E7"), ("22%", "#E7D7FF"), ("48%", "#CFE8FF"),
         ("72%", "#CFF7E8"), ("100%", "#FFE7C7")],
    ),
    (
        "V2 — May 31 (pink/purple/blue + mint + orange)",
        "rotate(0)",
        [("0%", "#FF85C0"), ("22%", "#B695FF"), ("48%", "#7FBDFF"),
         ("72%", "#5BE6B0"), ("100%", "#FFC080")],
    ),
    (
        "V3 — Jun 3 (pink/yellow/mint + orange tail)",
        "rotate(0)",
        [("0%", "#FF85C0"), ("22%", "#FFE49B"), ("48%", "#88E0B5"),
         ("72%", "#5BE6B0"), ("100%", "#FFC080")],
    ),
    (
        "V4 — current (pink/peach/yellow/mint)",
        "rotate(0)",
        [("0%", "#FF85C0"), ("35%", "#FFC4A8"), ("70%", "#FFE49B"),
         ("100%", "#88E0B5")],
    ),
]


def wave_svg(variant_idx, direction, stops):
    rects = ""
    heights = [0.30, 0.55, 0.88, 0.62, 0.36, 0.74, 0.50, 0.82, 0.40, 0.66,
               0.92, 0.58, 0.32, 0.70, 0.48, 0.85, 0.42, 0.60, 0.78, 0.34,
               0.66, 0.88, 0.50, 0.38, 0.72, 0.56, 0.30, 0.84]
    total_w = 360
    bar_w = (total_w - len(heights) * 2) / len(heights)
    height_px = 64
    for i, h in enumerate(heights):
        x = i * (bar_w + 2)
        bar_h = max(3, h * height_px)
        y = (height_px - bar_h) / 2
        rects += (
            f'<rect x="{x:.2f}" y="{y:.2f}" '
            f'width="{bar_w:.2f}" height="{bar_h:.2f}" '
            f'rx="{min(2, bar_w/2):.2f}" fill="url(#g{variant_idx})" />'
        )
    stop_html = "".join(
        f'<stop offset="{o}" stop-color="{c}"/>' for o, c in stops
    )
    return f"""
    <svg width="{total_w}" height="{height_px}" viewBox="0 0 {total_w} {height_px}">
      <defs>
        <linearGradient id="g{variant_idx}" gradientTransform="{direction}">
          {stop_html}
        </linearGradient>
      </defs>
      {rects}
    </svg>
    """


def build_html():
    rows = ""
    for i, (label, direction, stops) in enumerate(VARIANTS):
        stop_chips = " ".join(
            f'<span class="chip" style="background:{c}">{c}</span>'
            for _, c in stops
        )
        rows += f"""
        <section class="row">
          <div class="label">{label}</div>
          <div class="bubble">
            {wave_svg(i, direction, stops)}
          </div>
          <div class="stops">{stop_chips}</div>
        </section>
        """
    return f"""<!doctype html>
<html><head><meta charset="utf-8"><style>
  html, body {{
    margin: 0; padding: 0;
    font-family: Verdana, sans-serif; color: #000;
    background:
      radial-gradient(ellipse 90% 80% at 18% 14%, #ff9bc8 0%, transparent 62%),
      radial-gradient(ellipse 95% 85% at 84% 20%, #FFE49B 0%, transparent 62%),
      radial-gradient(ellipse 120% 100% at 50% 95%, #88E0B5 0%, transparent 62%),
      linear-gradient(135deg, #FF66AC 0%, #FFD66B 50%, #5FD2A0 100%);
    min-height: 100vh;
  }}
  .sheet {{
    max-width: 820px; margin: 0 auto;
    padding: 40px 24px;
  }}
  h1 {{
    text-align: center; font-size: 22pt; margin: 0 0 28px;
    text-transform: lowercase; font-weight: 600;
    text-shadow: 0 2px 4px rgba(255,255,255,0.4);
  }}
  .row {{
    margin-bottom: 24px;
  }}
  .label {{
    font-size: 11pt; font-weight: 600; margin-bottom: 8px;
    text-transform: lowercase;
  }}
  .bubble {{
    background: rgba(255,255,255,0.5);
    border-radius: 22px;
    padding: 18px 20px;
    box-shadow: 0 8px 22px rgba(0, 0, 0, 0.1);
    display: flex; align-items: center; justify-content: center;
    backdrop-filter: blur(6px);
  }}
  .stops {{
    margin-top: 6px;
    display: flex; gap: 6px; flex-wrap: wrap;
  }}
  .chip {{
    display: inline-block;
    padding: 2px 8px;
    border-radius: 999px;
    font-size: 9pt; font-weight: 600;
    color: #000;
    border: 1px solid rgba(0,0,0,0.15);
    box-shadow: 0 1px 3px rgba(0,0,0,0.05);
  }}
</style></head><body>
  <div class="sheet">
    <h1>audio-bubble waveform variants — pick one</h1>
    {rows}
  </div>
</body></html>"""


async def main():
    async with async_playwright() as pw:
        browser = await pw.chromium.launch()
        ctx = await browser.new_context(viewport={"width": 820, "height": 1100})
        page = await ctx.new_page()
        await page.set_content(build_html(), wait_until="domcontentloaded")
        await page.wait_for_timeout(400)
        await page.screenshot(
            path="/tmp/audio_variants.png", full_page=True
        )
        await ctx.close()
        await browser.close()
    print("Wrote /tmp/audio_variants.png")


if __name__ == "__main__":
    asyncio.run(main())
