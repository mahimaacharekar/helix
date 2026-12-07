import requests
import json
import time

URL = "http://127.0.0.1:8000/search/"
QUERY = "The ethical implications of generative AI in healthcare"
MODE = "executive"

def run_test():
    print(f"Sending research request for: '{QUERY}'")
    print("This involves full retrieval and synthesis via local 8B model. Waiting...")
    t0 = time.time()
    try:
        r = requests.post(URL, json={"query": QUERY, "mode": MODE}, timeout=900)
        elapsed = time.time() - t0
        print(f"Request finished in {elapsed:.2f} seconds.")
        
        if r.status_code == 200:
            data = r.json()
            print("\n--- RESEARCH SUMMARY ---")
            print(data.get('research', 'No synthesis content found.'))
            print("\n--- SOURCES ---")
            papers = data.get('papers', [])
            for i, p in enumerate(papers[:3]):
                print(f"{i+1}. {p.get('title')} ({p.get('year')}) - Citations: {p.get('citation_count')}")
            
            # Save to a file for easy reading
            with open("final_result.md", "w", encoding="utf-8") as f:
                f.write(f"# Research: {QUERY}\n\n")
                f.write(data.get('research', ''))
                f.write("\n\n## Sources\n")
                for p in papers:
                    f.write(f"- {p.get('title')} ({p.get('year')})\n")
            print("\n✅ Results saved to backend/final_result.md")
        else:
            print(f"Error {r.status_code}: {r.text}")
    except Exception as e:
        print(f"Exception: {e}")

if __name__ == "__main__":
    run_test()
