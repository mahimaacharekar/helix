import requests
import json

BASE_URL = "http://localhost:8000/search/"

def search(query, mode):
    print(f"\nSearching for: {query} (Mode: {mode})")
    
    payload = {
        "query": query,
        "mode": mode,
        "top_k": 2
    }
    
    try:
        response = requests.post(BASE_URL, json=payload, timeout=300)
        if response.status_code == 200:
            data = response.json()
            print("\n---------- AI RESPONSE ----------\n")
            
            research = data.get("research")
            if isinstance(research, dict):
                print(json.dumps(research, indent=2))
            else:
                print(research)
                
            print("\n---------------------------------\n")
        else:
            print(f"Error: {response.status_code} - {response.text}")
            
    except Exception as e:
        print(f"Failed: {e}")

if __name__ == "__main__":
    print("Helix Research Mode Tester")
    print("-------------------------")
    
    while True:
        query = input("\nEnter research topic (or 'q' to quit): ")
        if query.lower() == 'q':
            break
            
        print("\nAvailable Modes:")
        print("1. Executive Brief")
        print("2. Argument Map")
        print("3. Research Tree")
        
        mode_choice = input("Select mode (1-3): ")
        
        mode_map = {
            "1": "executive",
            "2": "argument_map",
            "3": "research_tree"
        }
        
        selected_mode = mode_map.get(mode_choice, "executive")
        
        search(query, selected_mode)
