import urllib.request
import re
import json

headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)'}
url = 'https://www.youtube.com/watch?v=8E6ILmXSD_A'
req = urllib.request.Request(url, headers=headers)
try:
    with urllib.request.urlopen(req) as resp:
        html = resp.read().decode('utf-8', errors='ignore')
    
    title_m = re.search(r'<title>(.*?)</title>', html)
    desc_m = re.search(r'"shortDescription":"(.*?)"', html)
    keywords_m = re.search(r'"keywords":(\[.*?\])', html)
    
    print('TITLE:', title_m.group(1) if title_m else 'None')
    if desc_m:
        raw_desc = desc_m.group(1).encode('utf-8').decode('unicode_escape')
        print('DESCRIPTION:\n', raw_desc)
    if keywords_m:
        print('KEYWORDS:', keywords_m.group(1))
except Exception as e:
    print('Error:', e)
