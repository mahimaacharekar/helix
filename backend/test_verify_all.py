"""
Final verification: all 3 modes must return HTTP 200.
"""
import requests, json

URL = "http://127.0.0.1:8000/search/"
QUERY = "impact of artificial intelligence on business strategies"

all_passed = True
for mode in ["executive", "argument_map", "research_tree"]:
    print(f"\n[{mode}] Sending request...")
    r = requests.post(URL, json={"query": QUERY, "mode": mode}, timeout=600)
    if r.status_code == 200:
        d = r.json()
        print(f"  ✓ OK — {len(d.get('papers', []))} papers, research type: {type(d.get('research')).__name__}")
    else:
        all_passed = False
        try:
            err = r.json()
            print(f"  ✗ FAILED ({r.status_code}) — {json.dumps(err, indent=2)[:1000]}")
        except Exception:
            print(f"  ✗ FAILED ({r.status_code}) — {r.text[:500]}")

print("\n" + ("✅ ALL MODES PASSED" if all_passed else "❌ SOME MODES FAILED"))
