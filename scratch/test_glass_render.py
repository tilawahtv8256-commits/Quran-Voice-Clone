import sys, os, time
from playwright.sync_api import sync_playwright

html = """<!DOCTYPE html>
<html>
<head>
  <meta charset='UTF-8'>
  <link href='https://fonts.googleapis.com/css2?family=Amiri:wght@700&family=Montserrat:wght@500;600;700&display=swap' rel='stylesheet'>
  <style>
    * { margin: 0; padding: 0; box-sizing: border-box; }
    body {
      width: 1920px;
      height: 1080px;
      background: transparent !important;
      display: flex;
      justify-content: center;
      align-items: center;
      font-family: 'Montserrat', sans-serif;
      position: relative;
    }
    .header-bar {
      position: absolute;
      top: 50px;
      display: flex;
      justify-content: space-between;
      width: 1720px;
      align-items: center;
    }
    .logo-badge {
      display: flex;
      align-items: center;
      gap: 12px;
      background: rgba(0,0,0,0.5);
      border: 1px solid rgba(255,215,0,0.3);
      padding: 8px 18px;
      border-radius: 12px;
      color: #ffd700;
      font-weight: 800;
      letter-spacing: 2px;
      font-size: 14px;
    }
    .surah-title-plate {
      text-align: right;
    }
    .surah-name-ar {
      font-family: 'Amiri', serif;
      font-size: 42px;
      color: #ffffff;
      text-shadow: 0 0 20px rgba(255,215,0,0.6);
    }
    .surah-name-en {
      font-size: 13px;
      font-weight: 700;
      letter-spacing: 3px;
      color: #cbd5e1;
      text-transform: uppercase;
    }
    .glass-card {
      width: 1540px;
      background: rgba(6, 10, 20, 0.65);
      backdrop-filter: blur(20px);
      -webkit-backdrop-filter: blur(20px);
      border: 1px solid rgba(255, 215, 0, 0.28);
      border-radius: 28px;
      padding: 42px 60px;
      box-shadow: 0 30px 80px rgba(0, 0, 0, 0.85), inset 0 1px 0 rgba(255, 255, 255, 0.15);
      display: flex;
      flex-direction: column;
      align-items: center;
      text-align: center;
      margin-top: 40px;
    }
    .ayah-badge {
      background: linear-gradient(135deg, rgba(255, 215, 0, 0.2) 0%, rgba(255, 180, 0, 0.08) 100%);
      border: 1px solid rgba(255, 215, 0, 0.4);
      border-radius: 50px;
      padding: 6px 26px;
      color: #ffd700;
      font-size: 15px;
      font-weight: 700;
      letter-spacing: 3px;
      text-transform: uppercase;
      margin-bottom: 22px;
      box-shadow: 0 0 15px rgba(255, 215, 0, 0.25);
    }
    .arabic-verse {
      font-family: 'Amiri', serif;
      font-size: 54px;
      line-height: 1.85;
      color: #ffffff;
      direction: rtl;
      font-weight: 700;
      text-shadow: 0 4px 25px rgba(0, 0, 0, 0.95), 0 0 30px rgba(255, 225, 150, 0.45);
      margin-bottom: 20px;
    }
    .ayah-marker {
      color: #ffd700;
      font-size: 46px;
      margin-right: 12px;
    }
    .translation-verse {
      font-family: 'Montserrat', sans-serif;
      font-size: 26px;
      line-height: 1.55;
      font-weight: 500;
      color: #f1f5f9;
      text-shadow: 0 2px 10px rgba(0, 0, 0, 0.95);
      max-width: 1300px;
    }
  </style>
</head>
<body>
  <div class="header-bar">
    <div class="logo-badge">✦ TILAWAH TV ✦</div>
    <div class="surah-title-plate">
      <div class="surah-name-ar">سُورَةُ مَرۡيَمَ</div>
      <div class="surah-name-en">SURAH MARYAM (19)</div>
    </div>
  </div>
  <div class="glass-card">
    <div class="ayah-badge">✦ AYAH 14 / 98 ✦</div>
    <div class="arabic-verse">وَبَرًّۢا بِوَٰلِدَيْهِ وَلَمْ يَكُن جَبَّارًا عَصِيًّۭا <span class="ayah-marker">﴿١٤﴾</span></div>
    <div class="translation-verse">And dutiful to his parents, and he was not a disobedient tyrant.</div>
  </div>
</body>
</html>"""

with sync_playwright() as p:
    browser = p.chromium.launch()
    page = browser.new_page(viewport={"width": 1920, "height": 1080})
    page.set_content(html, wait_until="networkidle")
    out_png = os.path.abspath("test_glass_slide.png")
    page.screenshot(path=out_png, omit_background=True)
    browser.close()
    print("Transparent glass slide rendered successfully:", out_png, os.path.getsize(out_png), "bytes")
