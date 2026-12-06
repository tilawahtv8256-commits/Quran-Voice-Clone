import json

transcript_path = r'C:/Users/Huzeif/.gemini/antigravity/brain/5e99282d-2f7c-4975-a8c4-e04e07987281/.system_generated/logs/transcript_full.jsonl'
with open(transcript_path, 'r', encoding='utf-8') as f:
    for line in f:
        data = json.loads(line)
        idx = data.get('step_index', 0)
        if 5764 <= idx <= 5856:
            calls = data.get('tool_calls', [])
            for c in calls:
                args = c.get('args', {})
                cmd = args.get('CommandLine', '')
                if cmd:
                    print(f"STEP {idx}: {cmd[:180]}")
