import requests
import json

BASE_URL = "http://localhost:8000/search/"

def diagnostic():
    query = "impact of artificial intelligence on business strategies"
    payload = {
        "query": query,
        "mode": "executive",
        "top_k": 3
    }
    
    print(f"Testing query: {query}")
    try:
        response = requests.post(BASE_URL, json=payload, timeout=300)
        print(f"Status Code: {response.status_code}")
        if response.status_code == 200:
            data = response.json()
            print("\nKeys in response:", data.keys())
            
            papers = data.get("papers", [])
            print(f"Number of papers returned: {len(papers)}")
            
            if papers:
                print("First paper sample:", json.dumps(papers[0], indent=2))
            
            research = data.get("research", "")
            print(f"\nResearch synthesis length: {len(str(research))}")
            if "No papers found" in str(research) or "Insufficient evidence" in str(research):
                 print("WARNING: Synthesis indicates no papers were found.")
            else:
                 print("Synthesis appears to have found content.")
                 
        else:
            print("Error response:", response.text)
    except Exception as e:
        print(f"Diagnostic failed: {e}")

if __name__ == "__main__":
    diagnostic()
