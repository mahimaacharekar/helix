import httpx
import asyncio

async def check():
    urls = [
        "https://api.openalex.org",
        "https://api.semanticscholar.org",
        "http://127.0.0.1:11434/api/generate"
    ]
    
    for url in urls:
        print(f"Checking {url}...")
        try:
            async with httpx.AsyncClient(timeout=5.0) as client:
                if "generate" in url:
                    # Just check if port is open
                    res = await client.get(url.replace("/api/generate", ""))
                else:
                    res = await client.get(url)
                print(f"  Result: {res.status_code}")
        except Exception as e:
            print(f"  Error: {e}")

if __name__ == "__main__":
    asyncio.run(check())
