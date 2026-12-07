import requests
import json
import time

def test_search():
    url = "http://127.0.0.1:8000/search/"
    payload = {
        "query": "microplastics marine life",
        "mode": "executive"
    }
    print("Testing /search/ endpoint...")
    try:
        response = requests.post(url, json=payload, timeout=60)
        print(f"Status: {response.status_code}")
        if response.status_code == 200:
            print("Success!")
        else:
            print(f"Error: {response.text}")
    except Exception as e:
        print(f"Request failed: {e}")

if __name__ == "__main__":
    test_search()
