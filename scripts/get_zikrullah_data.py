import urllib.request
import re
import json

headers = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
}
url = 'https://www.youtube.com/@ZikrullahTV/videos'
req = urllib.request.Request(url, headers=headers)

try:
    with urllib.request.urlopen(req, timeout=12) as resp:
        html = resp.read().decode('utf-8')

    m = re.search(r'var ytInitialData = ({.*?});</script>', html)
    if m:
        data = json.loads(m.group(1))
        tabs = data.get('contents', {}).get('twoColumnBrowseResultsRenderer', {}).get('tabs', [])
        videos = []
        for tab in tabs:
            tab_content = tab.get('tabRenderer', {}).get('content', {})
            rich_grid = tab_content.get('richGridRenderer', {})
            contents = rich_grid.get('contents', [])
            for c in contents:
                item = c.get('richItemRenderer', {}).get('content', {}).get('videoRenderer', {})
                if item:
                    title = item.get('title', {}).get('runs', [{}])[0].get('text', '')
                    vid_id = item.get('videoId', '')
                    views = item.get('viewCountText', {}).get('simpleText', '')
                    published = item.get('publishedTimeText', {}).get('simpleText', '')
                    thumbs = item.get('thumbnail', {}).get('thumbnails', [])
                    best_thumb = thumbs[-1].get('url', '') if thumbs else ''
                    if vid_id and title:
                        videos.append({
                            'id': vid_id,
                            'title': title,
                            'views': views,
                            'published': published,
                            'thumb': best_thumb
                        })

        print(f"Total videos parsed: {len(videos)}")
        for v in videos[:10]:
            print(f"- [{v['published']}] {v['title']} (Views: {v['views']}, ID: {v['id']})")

        with open('zikrullah_videos.json', 'w', encoding='utf-8') as f:
            json.dump(videos[:15], f, indent=2, ensure_ascii=False)
    else:
        print("ytInitialData pattern not found")
except Exception as e:
    print("Fetch error:", e)
