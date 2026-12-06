import urllib.request
import re
import os

req = urllib.request.Request('https://www.youtube.com/watch?v=S9x96qCZMH0', headers={'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)'})
html = urllib.request.urlopen(req).read().decode('utf-8')

# Search for channel name, avatar, logo
avatar_matches = re.findall(r'\"avatar\":\{\"thumbnails\":\[\{\"url\":\"(https://[^\"]+)\"', html)
if not avatar_matches:
    avatar_matches = re.findall(r'https://yt3\.[^\s\"\'\<\>]+', html)

print('Avatars found:', len(avatar_matches))
for i, url in enumerate(avatar_matches[:3]):
    print(f'Avatar URL {i}:', url)
    try:
        urllib.request.urlretrieve(url, f'tilawah_logo_{i}.jpg')
        print(f'Saved tilawah_logo_{i}.jpg')
    except Exception as e:
        print('Error:', e)

owner_matches = re.findall(r'\"ownerChannelName\":\"([^\"]+)\"', html)
if owner_matches:
    print('Owner channel:', owner_matches[0])
