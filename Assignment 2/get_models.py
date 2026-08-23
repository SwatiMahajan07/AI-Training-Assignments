import os
import json
import urllib.request

api_key = os.environ.get("GROQ_API_KEY")
if not api_key:
    print("GROQ_API_KEY not found")
else:
    url = "https://api.groq.com/openai/v1/models"
    req = urllib.request.Request(url, headers={"Authorization": f"Bearer {api_key}"})
    with urllib.request.urlopen(req) as response:
        data = json.loads(response.read().decode())
        print([m['id'] for m in data.get('data', [])])
