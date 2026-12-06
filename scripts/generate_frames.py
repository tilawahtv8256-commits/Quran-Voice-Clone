import os
import sys
from playwright.sync_api import sync_playwright

def generate_zikrullah_frames(out_dir="data/jobs/job_4936868aa59a/frames"):
    os.makedirs(out_dir, exist_ok=True)
    
    css = """
      * { margin: 0; padding: 0; box-sizing: border-box; }
      body {
        width: 1920px;
        height: 1080px;
        background: radial-gradient(circle at 50% 40%, #0d1e38 0%, #081120 50%, #03060a 100%);
        color: #ffffff;
        font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
        position: relative;
        overflow: hidden;
        display: flex;
        flex-direction: column;
        justify-content: center;
        align-items: center;
      }
      
      .vignette {
        position: absolute;
        inset: 0;
        background: radial-gradient(circle, transparent 35%, rgba(0,0,0,0.85) 100%);
        pointer-events: none;
      }
      
      .surah-badge {
        position: absolute;
        top: 50px;
        right: 70px;
        background: rgba(13, 27, 48, 0.75);
        border: 1.5px solid rgba(226, 199, 146, 0.6);
        border-radius: 14px;
        padding: 14px 28px;
        display: flex;
        flex-direction: column;
        align-items: flex-end;
        box-shadow: 0 10px 30px rgba(0,0,0,0.6), inset 0 0 20px rgba(226, 199, 146, 0.12);
      }
      .surah-badge-ar {
        font-family: 'Traditional Arabic', 'Amiri', 'Segoe UI', serif;
        font-size: 38px;
        font-weight: bold;
        color: #f3d488;
        text-shadow: 0 2px 10px rgba(243, 212, 136, 0.4);
        direction: rtl;
        line-height: 1.2;
      }
      .surah-badge-en {
        font-size: 13px;
        font-weight: 600;
        letter-spacing: 3px;
        color: rgba(255, 255, 255, 0.8);
        margin-top: 4px;
      }

      .channel-badge {
        position: absolute;
        top: 55px;
        left: 70px;
        display: flex;
        align-items: center;
        gap: 14px;
      }
      .channel-logo {
        width: 40px;
        height: 40px;
        border-radius: 50%;
        border: 1.5px solid rgba(226, 199, 146, 0.7);
        display: flex;
        align-items: center;
        justify-content: center;
        font-size: 20px;
        color: #f3d488;
        background: rgba(13, 27, 48, 0.6);
      }
      .channel-name {
        font-size: 14px;
        font-weight: 600;
        letter-spacing: 3px;
        color: rgba(255,255,255,0.9);
      }

      .recitation-container {
        width: 1560px;
        text-align: center;
        z-index: 2;
        padding: 20px 40px;
      }
      .arabic-text {
        font-family: 'Traditional Arabic', 'Amiri', 'Segoe UI', serif;
        font-size: 64px;
        line-height: 1.9;
        color: #ffffff;
        direction: rtl;
        text-shadow: 0 4px 25px rgba(0, 0, 0, 0.95), 0 0 35px rgba(255, 255, 255, 0.25);
        font-weight: bold;
        margin-bottom: 28px;
      }
      .ayah-number {
        display: inline-block;
        color: #f3d488;
        font-size: 54px;
        margin: 0 12px;
      }
      .translation-text {
        font-size: 27px;
        font-weight: 300;
        line-height: 1.6;
        color: #e2c792;
        text-shadow: 0 2px 10px rgba(0, 0, 0, 0.9);
        max-width: 1250px;
        margin: 0 auto;
      }

      .bottom-bar {
        position: absolute;
        bottom: 50px;
        display: flex;
        align-items: center;
        gap: 15px;
        font-size: 13px;
        color: rgba(255, 255, 255, 0.45);
        letter-spacing: 2px;
      }
      .divider {
        width: 45px;
        height: 1px;
        background: rgba(226, 199, 146, 0.4);
      }
    """

    scenes = [
        {
            "id": "frame_01_intro",
            "ar": "أَعُوذُ بِٱللَّهِ مِنَ ٱلشَّيْطَٰنِ ٱلرَّجِيمِ<br><span style='font-size:56px;'>بِسۡمِ ٱللَّهِ ٱلرَّحۡمَـٰنِ ٱلرَّحِیمِ</span>",
            "en": "\"I seek refuge in Allah from Satan, the accursed.<br>In the name of Allah, the Entirely Merciful, the Especially Merciful.\""
        },
        {
            "id": "frame_02_part1",
            "ar": "قُلۡ أَعُوذُ بِرَبِّ ٱلنَّاسِ <span class='ayah-number'>۝١</span> مَلِكِ ٱلنَّاسِ <span class='ayah-number'>۝٢</span> إِلَـٰهِ ٱلنَّاسِ <span class='ayah-number'>۝٣</span>",
            "en": "\"1. Say, 'I seek refuge in the Lord of mankind,<br>2. The Sovereign of mankind, 3. The God of mankind'\""
        },
        {
            "id": "frame_03_part2",
            "ar": "مِن شَرِّ ٱلۡوَسۡوَاسِ ٱلۡخَنَّاسِ <span class='ayah-number'>۝٤</span> ٱلَّذِی یُوَسۡوِسُ فِی صُدُورِ ٱلنَّاسِ <span class='ayah-number'>۝٥</span> مِنَ ٱلۡجِنَّةِ وَٱلنَّاسِ <span class='ayah-number'>۝٦</span>",
            "en": "\"4. From the evil of the retreating whisperer,<br>5. Who whispers into the breasts of mankind, 6. From among jinn and mankind.\""
        }
    ]

    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width": 1920, "height": 1080})
        
        for sc in scenes:
            html = f"""<!DOCTYPE html>
            <html>
            <head>
              <meta charset='UTF-8'>
              <style>{css}</style>
            </head>
            <body>
              <div class='vignette'></div>
              <div class='channel-badge'>
                <div class='channel-logo'>☪</div>
                <div class='channel-name'>ZIKRULLAH STUDIO</div>
              </div>
              <div class='surah-badge'>
                <div class='surah-badge-ar'>سُورَةُ النَّاسِ</div>
                <div class='surah-badge-en'>SURAH AN-NAAS • AYAH 1-6</div>
              </div>
              <div class='recitation-container'>
                <div class='arabic-text'>{sc['ar']}</div>
                <div class='translation-text'>{sc['en']}</div>
              </div>
              <div class='bottom-bar'>
                <div class='divider'></div>
                <span>HOLY QUR'AN • HEART-TOUCHING RECITATION</span>
                <div class='divider'></div>
              </div>
            </body>
            </html>"""
            
            page.set_content(html)
            img_path = os.path.join(out_dir, f"{sc['id']}.png")
            page.screenshot(path=img_path)
            print(f"Rendered: {img_path}")
            
        browser.close()
    print("All frames rendered successfully.")

if __name__ == "__main__":
    generate_zikrullah_frames()
