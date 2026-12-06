import json

transcript_path = r'C:/Users/Huzeif/.gemini/antigravity/brain/5e99282d-2f7c-4975-a8c4-e04e07987281/.system_generated/logs/transcript.jsonl'
with open(transcript_path, 'r', encoding='utf-8') as f:
    for line in f:
        data = json.loads(line)
        if data.get('source') == 'USER_EXPLICIT':
            content = data.get('content', '')
            if any(k in content.lower() for k in ['falaq', 'voicestudio', 'claim', 'achive', 'achieve']):
                print(f"STEP {data.get('step_index')}: {content[:200]}")
