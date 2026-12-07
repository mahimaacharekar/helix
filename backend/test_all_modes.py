import requests
import json

BASE_URL = "http://127.0.0.1:8000/search/"

def test(query, mode="executive"):
    print(f"\n--- Testing: '{query}' | mode={mode} ---")
    try:
        response = requests.post(BASE_URL, json={"query": query, "mode": mode}, timeout=300)
        print(f"Status: {response.status_code}")
        if response.status_code == 200:
            data = response.json()
            print(f"Papers: {len(data.get('papers', []))}")
            print(f"Research type: {type(data.get('research'))}")
            print("OK!")
        else:
            print("ERROR:", response.text[:2000])
    except Exception as e:
        print(f"Exception: {e}")

# Test various modes
test("impact of AI on business", "executive")
test("impact of AI on business", "argument_map")
test("impact of AI on business", "research_tree")

# Test with a query that might cause .format() to fail due to braces
test("What is the role of {attention} mechanisms in machine learning?", "executive")
test("How do neural networks learn? (and what is the learning rate)?", "executive")
