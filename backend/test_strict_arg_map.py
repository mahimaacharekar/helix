import requests, json, sys

# Ensure UTF-8 output
sys.stdout.reconfigure(encoding='utf-8')

URL = "http://127.0.0.1:8000/search/"
QUERY = "impact of transformer models on medical text analysis"

print(f"Testing Strict Argument Map for: '{QUERY}'\n")
try:
    r = requests.post(URL, json={"query": QUERY, "mode": "argument_map"}, timeout=600)
    if r.status_code == 200:
        content = r.json().get("research", "")
        print("OUTPUT:\n")
        print(content)
        print("\n" + "="*50)
        
        # Check for absolute rules
        if "[" in content or "]" in content:
            print("\n❌ VIOLATION: Square brackets found in output!")
        else:
            print("\n✅ OK: No square brackets found.")
            
        bad_markers = ["(Clear, specific claim)", "(Concrete finding", "[Source:"]
        if any(m in content for m in bad_markers):
             print("\n❌ VIOLATION: Instructional placeholders or old citation style found!")
        else:
            print("\n✅ OK: No instructional placeholders found.")

    else:
        print(f"FAILED: {r.status_code}\n{r.text}")
except Exception as e:
    print(f"ERROR: {e}")
