import requests


class SemanticScholarSearchTool:
    BASE_URL = "https://api.semanticscholar.org/graph/v1/paper/search"

    def search(self, query: str, max_results: int = 2):
        params = {
            "query": query,
            "limit": max_results,
            "fields": "title,abstract"
        }

        try:
            response = requests.get(self.BASE_URL, params=params, timeout=10)
            if response.status_code != 200:
                print(f"Semantic Scholar API error: {response.status_code}")
                return []
            
            data = response.json()
            results = []

            for paper in data.get("data", []):
                title = paper.get("title", "No Title")
                summary = paper.get("abstract")
                
                if not summary:
                    summary = "Abstract not available."

                results.append({
                    "title": title,
                    "summary": summary,
                    "source": "Semantic Scholar"
                })

            return results

        except Exception as e:
            print(f"Semantic Scholar search failed: {e}")
            return []
