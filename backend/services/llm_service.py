import requests
import json
import os

# Configuration (duplicated here to avoid complex imports for now)
OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434/api/generate")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "qwen2.5:0.5b")

class LLMService:
    def __init__(self):
        self.base_url = OLLAMA_BASE_URL
        self.model = OLLAMA_MODEL

    def generate(self, system_prompt: str, user_prompt: str, json_mode: bool = False):
        full_prompt = f"{system_prompt}\n\n{user_prompt}"
        
        payload = {
            "model": self.model,
            "prompt": full_prompt,
            "stream": False,  # Backend mode, stream=False makes processing easier
            "temperature": 0.2
        }
        
        if json_mode:
            payload["format"] = "json"

        try:
            print(f"Generating with model: {self.model}")
            response = requests.post(self.base_url, json=payload, timeout=120)
            response.raise_for_status()
            
            data = response.json()
            return data.get("response", "")
            
        except Exception as e:
            print(f"LLM Error: {e}")
            return f"Error generating response: {e}"
