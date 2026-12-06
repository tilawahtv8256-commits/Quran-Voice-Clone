import json

transcript_path = r'C:/Users/Huzeif/.gemini/antigravity/brain/5e99282d-2f7c-4975-a8c4-e04e07987281/.system_generated/logs/transcript.jsonl'
with open(transcript_path, 'r', encoding='utf-8') as f:
    for line in f:
        data = json.loads(line)
        idx = data.get('step_index', 0)
        if 5759 <= idx <= 5856:
            calls = data.get('tool_calls', [])
            for c in calls:
                print(f"STEP {idx} CALL: {c.get('name')} -> {str(c.get('arguments'))[:120]}")
            if data.get('source') == 'PLANNER_RESPONSE' and not calls:
                print(f"STEP {idx} MSG: {data.get('content')[:120]}")
