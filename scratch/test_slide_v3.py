import sys, os
from playwright.sync_api import sync_playwright

cfg = {
    "bg_color": "#080301",
    "bg_image": """
      radial-gradient(circle at 50% 42%, rgba(255, 120, 20, 0.42) 0%, rgba(200, 60, 0, 0.22) 32%, rgba(100, 25, 0, 0.08) 58%, transparent 75%),
      radial-gradient(circle at 82% 16%, rgba(255, 200, 80, 0.25) 0%, rgba(180, 80, 10, 0.1) 40%, transparent 65%),
      radial-gradient(circle at 50% 50%, #160803 0%, #0c0402 55%, #050100 100%)
    """,
    "glow_color": "rgba(255, 140, 20, 0.35)",
    "accent_marker": "#f7e2a9",
    "counter_color": "#f7e7c4"
}

logo_file = os.path.abspath("assets/tilawah_logo.png")
if not os.path.exists(logo_file):
    logo_file = os.path.abspath("tilawah_logo.png")

import base64
if os.path.exists(logo_file):
    with open(logo_file, "rb") as lf:
        logo_b64 = base64.b64encode(lf.read()).decode("utf-8")
    logo_html = f"<img class='channel-logo' src='data:image/png;base64,{logo_b64}' alt='Tilawah TV' />"
else:
    logo_html = ""

css = f"""
  * {{ margin: 0; padding: 0; box-sizing: border-box; }}
  body {{
    width: 1920px;
    height: 1080px;
    background-color: {cfg['bg_color']};
    background-image: {cfg['bg_image']};
    color: #ffffff;
    font-family: 'Montserrat', sans-serif;
    position: relative;
    overflow: hidden;
    display: flex;
    flex-direction: column;
    justify-content: center;
    align-items: center;
  }}
  .cosmic-glow {{
    position: absolute;
    top: 25%;
    left: 50%;
    transform: translate(-50%, -50%);
    width: 900px;
    height: 550px;
    background: radial-gradient(ellipse at center, {cfg['glow_color']} 0%, rgba(0, 0, 0, 0.05) 55%, transparent 70%);
    filter: blur(50px);
    pointer-events: none;
  }}
  .vignette {{
    position: absolute;
    inset: 0;
    background: radial-gradient(circle at 50% 48%, transparent 40%, rgba(0,0,0,0.65) 75%, rgba(0,0,0,0.92) 100%);
    pointer-events: none;
  }}
  .channel-logo {{
    position: absolute;
    top: 45px;
    left: 65px;
    width: 110px;
    height: 122px;
    object-fit: contain;
    border-radius: 10px;
    border: 2px solid rgba(255, 255, 255, 0.6);
    box-shadow: 0 8px 25px rgba(0, 0, 0, 0.95), 0 0 16px rgba(255, 255, 255, 0.25);
    z-index: 5;
  }}
  .surah-header {{
    position: absolute;
    top: 45px;
    right: 75px;
    display: flex;
    flex-direction: column;
    align-items: center;
    filter: drop-shadow(0 4px 15px rgba(0,0,0,0.9));
    z-index: 5;
  }}
  .surah-name-ar {{
    font-family: 'Amiri', serif;
    font-size: 58px;
    font-weight: 700;
    color: #ffffff;
    direction: rtl;
    line-height: 1.1;
    text-shadow: 0 0 25px rgba(255, 220, 150, 0.7), 0 2px 6px rgba(0,0,0,0.9);
  }}
  .surah-name-en {{
    font-family: 'Montserrat', sans-serif;
    font-size: 15px;
    font-weight: 800;
    letter-spacing: 4px;
    color: #ffffff;
    text-transform: uppercase;
    margin-top: 4px;
    text-shadow: 0 2px 6px rgba(0,0,0,0.9);
  }}
  .recitation-container {{
    width: 1550px;
    text-align: center;
    z-index: 2;
    padding: 0 40px;
    display: flex;
    flex-direction: column;
    align-items: center;
    margin-top: -20px;
  }}
  .arabic-verse {{
    font-family: 'Amiri', serif;
    font-size: 64px;
    line-height: 1.8;
    color: #ffffff;
    direction: rtl;
    font-weight: 700;
    text-shadow: 0 4px 25px rgba(0, 0, 0, 0.95), 0 0 25px rgba(255, 255, 255, 0.25);
    margin-bottom: 22px;
    width: 100%;
  }}
  .ayah-marker {{
    display: inline-block;
    margin-right: 12px;
    color: {cfg['accent_marker']};
    font-family: 'Amiri', serif;
    font-size: 54px;
    filter: drop-shadow(0 2px 8px rgba(0,0,0,0.9));
  }}
  .translation-verse {{
    font-family: 'Montserrat', sans-serif;
    font-size: 32px;
    font-weight: 600;
    line-height: 1.5;
    color: #ffffff;
    text-shadow: 0 3px 15px rgba(0, 0, 0, 0.95), 0 1px 3px rgba(0,0,0,0.9);
    max-width: 1300px;
    letter-spacing: 0.5px;
  }}
  .ayah-counter {{
    position: absolute;
    bottom: 55px;
    font-family: 'Great Vibes', cursive;
    font-size: 52px;
    color: {cfg['counter_color']};
    text-shadow: 0 3px 15px rgba(0,0,0,0.9), 0 0 15px rgba(247, 231, 196, 0.3);
    z-index: 2;
  }}
"""

html = f"""<!DOCTYPE html>
<html>
<head>
  <meta charset='UTF-8'>
  <link href='https://fonts.googleapis.com/css2?family=Amiri:wght@700&family=Montserrat:wght@500;600;700;800&family=Great+Vibes&display=swap' rel='stylesheet'>
  <style>{css}</style>
</head>
<body>
  <div class='cosmic-glow'></div>
  <div class='vignette'></div>
  {logo_html}
  <div class='surah-header'>
    <div class='surah-name-ar'>سُورَةُ يسٓ</div>
    <div class='surah-name-en'>SURAH YASEEN</div>
  </div>
  <div class='recitation-container'>
    <div class='arabic-verse'>يسٓ <span class='ayah-marker'>﴿١﴾</span></div>
    <div class='translation-verse'>Ya, Seen.</div>
  </div>
  <div class='ayah-counter'>Ayah 1</div>
</body>
</html>"""

with sync_playwright() as p:
    browser = p.chromium.launch()
    page = browser.new_page(viewport={"width": 1920, "height": 1080})
    page.set_content(html, wait_until="networkidle")
    out_img = os.path.abspath("scratch/test_fixed_yaseen_slide.png")
    page.screenshot(path=out_img)
    browser.close()
    print("Fixed slide generated successfully:", out_img, os.path.getsize(out_img), "bytes")
