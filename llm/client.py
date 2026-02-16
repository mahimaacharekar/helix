import json
import requests
from config import OLLAMA_BASE_URL, OLLAMA_MODEL


class LLMClient:
    """Client for interacting with Ollama."""

    def __init__(self, model=OLLAMA_MODEL):
        """Initialize the client with model and base URL."""
        self.model = model
        self.base_url = OLLAMA_BASE_URL

    def generate(self, system_prompt: str, user_prompt: str):
        """Generate a response from the LLM."""
        full_prompt = f"{system_prompt}\n\n{user_prompt}"

        try:
            print(f"Generating response with {self.model} (streaming)...")
            response = requests.post(
                self.base_url,
                json={
                    "model": self.model,
                    "prompt": full_prompt,
                    "stream": True,
                    "temperature": 0.2
                },
                stream=True
            )
            response.raise_for_status()

            complete_response = ""
            for line in response.iter_lines():
                if line:
                    try:
                        json_response = json.loads(line)
                        chunk = json_response.get("response", "")
                        complete_response += chunk
                        print(chunk, end="", flush=True)  # Print chunk as it arrives
                        if json_response.get("done", False):
                            break
                    except json.JSONDecodeError:
                        continue
            print()  # Newline after streaming completes
            return complete_response

        except requests.exceptions.RequestException as e:
            print(f"Error communicating with Ollama: {e}")
            raise Exception(f"Ollama request failed: {e}")
        except json.JSONDecodeError:
            print("Error decoding JSON response from Ollama")
            raise Exception("Invalid JSON response from Ollama")

