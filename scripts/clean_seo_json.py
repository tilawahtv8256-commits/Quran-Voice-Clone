import json

with open('data/surah_seo_knowledge.json', 'r', encoding='utf-8') as f:
    text = f.read()

# Replace \u0007 or literal \x07 with apostrophe
text_fixed = text.replace('\\u0007', "'").replace('\x07', "'")

# Validate valid json
data = json.loads(text_fixed)
with open('data/surah_seo_knowledge.json', 'w', encoding='utf-8') as f:
    json.dump(data, f, ensure_ascii=False, indent=2)

print('Successfully cleaned data/surah_seo_knowledge.json!')
