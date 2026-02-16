import requests
import json

BASE_URL = "http://localhost:8000/search/"

def test_mode(mode):
    print(f"\nTesting mode: {mode}")
    payload = {
        "query": "Impact of AI on software engineering",
        "top_k": 2,
        "mode": mode
    }
    
    try:
        response = requests.post(BASE_URL, json=payload)
        response.raise_for_status()
        data = response.json()
        
        print("Status: Success")
        print("Research Output Preview:")
        print("-" * 40)
        # Handle dict or str output
        research = data.get("research")
        if isinstance(research, dict):
            print(json.dumps(research, indent=2))
        else:
            print(research)
        print("-" * 40)
        
    except Exception as e:
        print(f"Failed: {e}")
        if response:
            print(response.text)

if __name__ == "__main__":
    # Test all 3 modes
    test_mode("executive")
    test_mode("argument_map")
    test_mode("research_tree")
