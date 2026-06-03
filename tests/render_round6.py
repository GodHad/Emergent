"""
Two previews:

1) /tmp/splash_position.png — splash with title + heart moved per user's
   round-6 instruction (title +2cm, heart +3cm from prior baseline).
   Single phone frame with the CURRENT geometric heart.

2) /tmp/heart_shape_options.png — 6 shape variants of the splash heart,
   all rendered side-by-side at the same size with the same hardcoded
   pink/purple/blue linear diagonal gradient on a black backdrop. The
   first cell is the CURRENT shape so the user can compare each
   alternative against the baseline.
"""
import asyncio
from playwright.async_api import async_playwright

# ----- Heart shape variants (viewBox 100x90) ----------------------------

# H1 - CURRENT geometric (sharper bottom point)
H1 = ("H1 — current geometric (sharp bottom)",
      "M50 88 L 8 46 C -2 30, 6 8, 26 6 "
      "C 38 5, 47 12, 50 24 "
      "C 53 12, 62 5, 74 6 "
      "C 94 8, 102 30, 92 46 "
      "L 50 88 Z")

# H2 - rounder, classic plump heart (gentler curves, no straight bottom edges)
H2 = ("H2 — softer classic (plumper, rounded sides)",
      "M50 86 "
      "C 18 70, 4 50, 4 30 "
      "C 4 12, 18 4, 30 4 "
      "C 40 4, 47 10, 50 22 "
      "C 53 10, 60 4, 70 4 "
      "C 82 4, 96 12, 96 30 "
      "C 96 50, 82 70, 50 86 Z")

# H3 - taller, narrower (more vertical), still geometric
H3 = ("H3 — taller / more vertical",
      "M50 92 L 14 50 "
      "C 4 36, 10 8, 28 6 "
      "C 39 6, 47 13, 50 26 "
      "C 53 13, 61 6, 72 6 "
      "C 90 8, 96 36, 86 50 "
      "L 50 92 Z")

# H4 - wider, squatter (less tall, more horizontal)
H4 = ("H4 — wider / squatter",
      "M50 82 L 6 44 "
      "C -4 30, 4 6, 24 4 "
      "C 38 4, 47 12, 50 22 "
      "C 53 12, 62 4, 76 4 "
      "C 96 6, 104 30, 94 44 "
      "L 50 82 Z")

# H5 - Apple-style heart (smoother iOS curves, slight bump at top dip)
H5 = ("H5 — apple-style ios heart",
      "M50 88 "
      "C 20 70, 4 52, 4 30 "
      "C 4 14, 16 6, 28 6 "
      "C 40 6, 48 14, 50 24 "
      "C 52 14, 60 6, 72 6 "
      "C 84 6, 96 14, 96 30 "
      "C 96 52, 80 70, 50 88 Z")

# H6 - sharper geometric (deeper top dip + more angular sides)
H6 = ("H6 — sharper / more angular",
      "M50 90 L 4 46 "
      "C -4 28, 4 6, 22 4 "
      "C 36 4, 46 12, 50 28 "
      "C 54 12, 64 4, 78 4 "
      "C 96 6, 104 28, 96 46 "
      "L 50 90 Z")

VARIANTS = [H1, H2, H3, H4, H5, H6]


def heart_card(label, path):
    return f"""
    <div class="card">
      <div class="cardlabel">{label}</div>
      <div class="phone">
        <svg viewBox="0 0 100 90" preserveAspectRatio="xMidYMid meet">
          <defs>
            <linearGradient id="g-{label.split()[0]}" x1="0%" y1="0%" x2="100%" y2="100%">
              <stop offset="0%"   stop-color="#ff7fb8"/>
              <stop offset="50%"  stop-color="#b695ff"/>
              <stop offset="100%" stop-color="#7fbdff"/>
            </linearGradient>
          </defs>
          <path fill="url(#g-{label.split()[0]})" d="{path}"/>
        </svg>
      </div>
    </div>"""


HEART_HTML = f"""<!doctype html>
<html><head><meta charset="utf-8"><style>
  html, body {{ margin:0; padding:0; font-family: Verdana, sans-serif; color:#000; }}
  body {{
    background:#1a1a1a; padding: 28px 20px;
    color:#fff;
  }}
  h1 {{
    text-align:center; font-size: 16pt; font-weight: 600;
    text-transform: lowercase; margin: 0 0 22px;
  }}
  .grid {{
    display: grid;
    grid-template-columns: repeat(3, 1fr);
    gap: 22px;
    max-width: 880px; margin: 0 auto;
  }}
  .card {{ }}
  .cardlabel {{
    font-size: 11pt; margin-bottom: 6px;
    text-align:center; opacity: 0.85;
  }}
  .phone {{
    background:#000;
    border-radius: 18px;
    padding: 26px 16px;
    display:flex; align-items:center; justify-content:center;
    box-shadow: 0 10px 24px rgba(0,0,0,0.35);
    aspect-ratio: 9/16;
  }}
  .phone svg {{ width: 80%; height: auto; display:block; filter: drop-shadow(0 8px 20px rgba(0,0,0,0.3)); }}
</style></head><body>
  <h1>splash heart — shape options (round 6)</h1>
  <div class="grid">
    {"".join(heart_card(label, path) for label, path in VARIANTS)}
  </div>
</body></html>"""


# ----- Splash position preview ------------------------------------------

# Approximate "2cm" and "3cm" using CSS cm units (most browsers ≈ 96 px/in)
SPLASH_HTML = """<!doctype html>
<html><head><meta charset="utf-8"><style>
  html, body { margin:0; padding:0; height:100%; }
  body { display:flex; align-items:center; justify-content:center;
         background:#222; font-family: Verdana, sans-serif; }
  .frame {
    width: 390px; height: 800px;
    background: #000; color: #fff;
    border-radius: 36px;
    position: relative; overflow: hidden;
    box-shadow: 0 30px 60px rgba(0,0,0,0.4);
  }
  .splash__title {
    position: absolute;
    top: calc(6vh + 2cm);
    left: 0; right: 0;
    color: #fff;
    font-size: clamp(28px, 7vw, 56px);
    font-weight: 400;
    letter-spacing: -0.02em;
    line-height: 1.1;
    white-space: nowrap;
    text-align: center;
  }
  .splash__heart {
    position: absolute;
    top: calc(18% + 3cm);
    left: 50%;
    transform: translateX(-50%);
    width: clamp(220px, 78vw, 380px);
    height: auto;
    display: block;
  }
  .splash__credits {
    position: absolute;
    bottom: 4vh; left:0; right:0;
    text-align:center; font-size: 11pt; line-height: 1.55; color:#fff;
  }
  .gap { height: 12px; }
</style></head><body>
  <div class="frame">
    <div class="splash__title">danya &amp; rachel</div>
    <svg class="splash__heart" viewBox="0 0 100 90" xmlns="http://www.w3.org/2000/svg">
      <defs>
        <linearGradient id="hg" x1="0%" y1="0%" x2="100%" y2="100%">
          <stop offset="0%"   stop-color="#ff7fb8"/>
          <stop offset="50%"  stop-color="#b695ff"/>
          <stop offset="100%" stop-color="#7fbdff"/>
        </linearGradient>
      </defs>
      <path fill="url(#hg)" d="M50 88 L 8 46 C -2 30, 6 8, 26 6 C 38 5, 47 12, 50 24 C 53 12, 62 5, 74 6 C 94 8, 102 30, 92 46 L 50 88 Z"/>
    </svg>
    <div class="splash__credits">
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


async def render(html, path, vp):
    async with async_playwright() as pw:
        b = await pw.chromium.launch()
        ctx = await b.new_context(viewport={"width": vp[0], "height": vp[1]})
        p = await ctx.new_page()
        await p.set_content(html, wait_until="domcontentloaded")
        await p.wait_for_timeout(400)
        await p.screenshot(path=path, full_page=True)
        await ctx.close()
        await b.close()


async def main():
    await render(SPLASH_HTML, "/tmp/splash_position.png", vp=(480, 880))
    await render(HEART_HTML, "/tmp/heart_shape_options.png", vp=(960, 1100))
    print("Wrote /tmp/splash_position.png and /tmp/heart_shape_options.png")


if __name__ == "__main__":
    asyncio.run(main())
