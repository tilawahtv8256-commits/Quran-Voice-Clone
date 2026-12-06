import json

transcript_path = r'C:/Users/Huzeif/.gemini/antigravity/brain/5e99282d-2f7c-4975-a8c4-e04e07987281/.system_generated/logs/transcript_full.jsonl'
with open(transcript_path, 'r', encoding='utf-8') as f:
    for line in f:
        data = json.loads(line)
        idx = data.get('step_index', 0)
        if idx in (5772, 5774, 5776, 5778, 5780):
            print(f"=== STEP {idx} ===")
            print(json.dumps(data.get('tool_calls'), indent=2))
