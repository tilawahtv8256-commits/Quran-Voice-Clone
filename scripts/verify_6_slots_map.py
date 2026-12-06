import json

with open('data/dawateislami_qari_asad_map.json', 'r', encoding='utf-8') as f:
    d = json.load(f)

test_surahs = [36, 5, 19, 114, 32, 113]
for s in test_surahs:
    fn = d.get(str(s))
    print(f"Surah {s}: {fn}")
