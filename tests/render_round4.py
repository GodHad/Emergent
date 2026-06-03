"""
Render two comparison sheets:

1) /tmp/splash_variants.png  — 2 splash candidates for the "original" splash:
     A) NO title (heart + credits only, 5-sec) — what we have now
     B) WITH title "danya & rachel" above the heart (5-sec)
   Both use the same hardcoded linear-diagonal pink→purple→blue heart and
   black background; only the title block differs.

2) /tmp/audio_button_variants.png — 5 daytime variants of the play/pause
   audio button gradient, shown against the day-palette background inside a
   translucent white pill (matches how the audio bubble actually renders):
     B1 — Jun 3 (d9dad6d): 3-stop diagonal pink→yellow→mint (lighter mint)
     B2 — Jun 3 (8ab374b): 3-stop diagonal pink→yellow→mint (deeper mint)
     B3 — Jun 3 (2b49581): vivid 6-stop swag w/ pink loop-back
     B4 — Jun 3 (a5bcf73): vivid 6-stop swag w/ mint replacing pink (kills smudge)
     B5 — CURRENT V4: 4-stop horizontal pink→peach→yellow→mint
"""
import asyncio
from playwright.async_api import async_playwright


# -----------------------------------------------------------------------------
# SPLASH variants
# -----------------------------------------------------------------------------
def splash_frame(title: str | None) -> str:
    title_html = (
        f'<div class="title">{title}</div>' if title else ""
    )
    return f"""
    <div class="frame">
      <div class="label">{'WITH TITLE' if title else 'NO TITLE (current)'}</div>
      {title_html}
      <svg class="heart" viewBox="0 0 100 90" xmlns="http://www.w3.org/2000/svg">
        <defs>
          <linearGradient id="hg{1 if title else 0}" x1="0%" y1="0%" x2="100%" y2="100%">
            <stop offset="0%"   stop-color="#ff7fb8"/>
            <stop offset="50%"  stop-color="#b695ff"/>
            <stop offset="100%" stop-color="#7fbdff"/>
          </linearGradient>
        </defs>
        <path fill="url(#hg{1 if title else 0})"
              d="M50 88 L 8 46 C -2 30, 6 8, 26 6 C 38 5, 47 12, 50 24
                 C 53 12, 62 5, 74 6 C 94 8, 102 30, 92 46 L 50 88 Z"/>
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
    """


SPLASH_HTML = f"""<!doctype html>
<html><head><meta charset="utf-8"><style>
  html, body {{ margin:0; padding:0; height:100%; }}
  body {{
    display:flex; gap: 24px; padding: 32px;
    align-items:center; justify-content:center;
    background:#222; font-family: Verdana, sans-serif;
  }}
  .frame {{
    width: 340px; height: 640px;
    background: #000; color: #fff;
    border-radius: 32px;
    position: relative; overflow: hidden;
    box-shadow: 0 20px 40px rgba(0,0,0,0.4);
  }}
  .label {{
    position:absolute; top: 14px; left:0; right:0;
    text-align:center; font-size: 9pt; opacity: 0.4;
    letter-spacing: 0.08em; text-transform: uppercase;
  }}
  .title {{
    position:absolute; top: 22%; left: 0; right: 0;
    text-align: center; color: #fff;
    font-size: clamp(22px, 5.5vw, 36px);
    letter-spacing: -0.02em;
  }}
  .heart {{
    position:absolute; top: 38%; left: 50%; transform: translateX(-50%);
    width: 42%;
  }}
  .credits {{
    position:absolute; bottom: 4%; left:0; right:0;
    text-align:center; font-size: 10pt; line-height: 1.55; color:#fff;
  }}
  .gap {{ height: 10px; }}
</style></head><body>
  {splash_frame(None)}
  {splash_frame('danya &amp; rachel')}
</body></html>"""


# -----------------------------------------------------------------------------
# AUDIO BUTTON variants
# -----------------------------------------------------------------------------
AUDIO_VARIANTS = [
    {
        "id": "b1",
        "label": "B1 — Jun 3 d9dad6d (3-stop, lighter mint)",
        "kind": "linear",
        "transform": "rotate(135)",
        "stops": [("0%", "#FF85C0"), ("50%", "#FFE49B"), ("100%", "#A8E6CF")],
    },
    {
        "id": "b2",
        "label": "B2 — Jun 3 8ab374b (3-stop, deeper mint)",
        "kind": "linear",
        "transform": "rotate(135)",
        "stops": [("0%", "#FF85C0"), ("50%", "#FFE49B"), ("100%", "#88E0B5")],
    },
    {
        "id": "b3",
        "label": "B3 — Jun 3 2b49581 (vivid 6-stop, pink loop)",
        "kind": "linear",
        "transform": "rotate(135)",
        "stops": [("0%", "#FF66AC"), ("20%", "#FFE049"), ("40%", "#3FE2A5"),
                  ("60%", "#FF66AC"), ("80%", "#FFE049"), ("100%", "#3FE2A5")],
    },
    {
        "id": "b4",
        "label": "B4 — Jun 3 a5bcf73 (vivid 6-stop swag, mint replaces smudge)",
        "kind": "linear",
        "transform": "rotate(135)",
        "stops": [("0%", "#FF66AC"), ("20%", "#FFE049"), ("40%", "#3FE2A5"),
                  ("60%", "#3FE2A5"), ("80%", "#FFE049"), ("100%", "#3FE2A5")],
    },
    {
        "id": "b5",
        "label": "B5 — CURRENT V4 (4-stop horizontal, matches waveform)",
        "kind": "linear",
        "transform": "rotate(0)",
        "stops": [("0%", "#FF85C0"), ("35%", "#FFC4A8"),
                  ("70%", "#FFE49B"), ("100%", "#88E0B5")],
    },
]


def audio_pill(v) -> str:
    stops = "".join(f'<stop offset="{o}" stop-color="{c}"/>' for o, c in v["stops"])
    return f"""
    <section class="row">
      <div class="vlabel">{v['label']}</div>
      <div class="pill">
        <!-- play button -->
        <div class="circle">
          <svg width="22" height="22" viewBox="0 0 24 24">
            <defs>
              <linearGradient id="p-{v['id']}" gradientTransform="{v['transform']}">{stops}</linearGradient>
            </defs>
            <path fill="url(#p-{v['id']})" d="M7 5v14l12-7z"/>
          </svg>
        </div>
        <!-- pause button -->
        <div class="circle">
          <svg width="22" height="22" viewBox="0 0 24 24">
            <defs>
              <linearGradient id="pa-{v['id']}" gradientTransform="{v['transform']}">{stops}</linearGradient>
            </defs>
            <rect x="6" y="5" width="4" height="14" rx="1" fill="url(#pa-{v['id']})"/>
            <rect x="14" y="5" width="4" height="14" rx="1" fill="url(#pa-{v['id']})"/>
          </svg>
        </div>
        <span class="dur">0:08</span>
      </div>
      <div class="chips">
        {"".join(f'<span class="chip" style="background:{c}">{c}</span>' for _, c in v['stops'])}
      </div>
    </section>
    """


AUDIO_HTML = f"""<!doctype html>
<html><head><meta charset="utf-8"><style>
  html, body {{ margin:0; padding:0; font-family: Verdana, sans-serif; color:#000; }}
  body {{
    background:
      radial-gradient(ellipse 90% 80% at 18% 14%, #ff9bc8 0%, transparent 62%),
      radial-gradient(ellipse 95% 85% at 84% 20%, #FFE49B 0%, transparent 62%),
      radial-gradient(ellipse 120% 100% at 50% 95%, #88E0B5 0%, transparent 62%),
      linear-gradient(135deg, #FF66AC 0%, #FFD66B 50%, #5FD2A0 100%);
    min-height: 100vh;
    padding: 32px 0;
  }}
  .sheet {{ max-width: 700px; margin: 0 auto; padding: 0 16px; }}
  h1 {{
    text-align:center; font-size: 18pt; font-weight: 600;
    text-transform: lowercase; margin: 0 0 28px;
    text-shadow: 0 2px 4px rgba(255,255,255,0.4);
  }}
  .row {{ margin-bottom: 22px; }}
  .vlabel {{
    font-size: 10pt; font-weight: 600; margin-bottom: 6px;
    text-transform: lowercase;
  }}
  .pill {{
    background: rgba(255,255,255,0.5);
    backdrop-filter: blur(6px);
    border-radius: 22px;
    padding: 12px 16px;
    box-shadow: 0 6px 18px rgba(0,0,0,0.1);
    display:flex; align-items:center; gap: 12px;
    width: fit-content;
  }}
  .circle {{
    width: 32px; height: 32px;
    border-radius: 999px;
    background: rgba(255,255,255,0.65);
    display:flex; align-items:center; justify-content:center;
    box-shadow: 0 2px 4px rgba(0,0,0,0.06);
  }}
  .dur {{ font-size: 11pt; opacity: 0.7; }}
  .chips {{ margin-top: 6px; display:flex; gap:4px; flex-wrap: wrap; }}
  .chip {{
    display:inline-block; padding: 2px 7px;
    border-radius: 999px;
    font-size: 8pt; font-weight: 600;
    color:#000;
    border: 1px solid rgba(0,0,0,0.15);
    box-shadow: 0 1px 2px rgba(0,0,0,0.05);
  }}
</style></head><body>
  <div class="sheet">
    <h1>play / pause button — daytime variants</h1>
    {"".join(audio_pill(v) for v in AUDIO_VARIANTS)}
  </div>
</body></html>"""


# -----------------------------------------------------------------------------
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
    await render(SPLASH_HTML, "/tmp/splash_variants.png", vp=(820, 760))
    await render(AUDIO_HTML, "/tmp/audio_button_variants.png", vp=(720, 900))
    print("Wrote /tmp/splash_variants.png and /tmp/audio_button_variants.png")


if __name__ == "__main__":
    asyncio.run(main())
