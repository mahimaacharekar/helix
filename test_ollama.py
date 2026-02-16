import requests

response = requests.post(
    "http://localhost:11434/api/generate",
    json={
        "model": "qwen3:4b",
        "prompt": "Say hello in one sentence.",
        "stream": False
    }
)

print(response.json())

