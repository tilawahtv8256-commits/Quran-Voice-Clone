import json

transcript_path = r'C:/Users/Huzeif/.gemini/antigravity/brain/5e99282d-2f7c-4975-a8c4-e04e07987281/.system_generated/logs/transcript.jsonl'
with open(transcript_path, 'r', encoding='utf-8') as f:
    for line in f:
        data = json.loads(line)
        idx = data.get('step_index', 0)
        if 5750 <= idx <= 5865:
            src = data.get('source')
            if src == 'PLANNER_RESPONSE':
                text = data.get('content', '')
                calls = data.get('tool_calls', [])
                if calls:
                    c_info = [(c.get('name'), str(c.get('arguments'))[:80]) for c in calls]
                    print(f"STEP {idx} AGENT CALLS: {c_info}")
                elif text:
                    print(f"STEP {idx} AGENT TEXT: {text[:150]}...")
            elif src == 'USER_EXPLICIT':
                print(f"STEP {idx} USER: {data.get('content', '')[:120]}")
