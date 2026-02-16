import requests


class OpenAlexSearchTool:
    def search(self, query: str, max_results: int = 2):
        print(f"Searching OpenAlex for: {query}")
        try:
            url = f"https://api.openalex.org/works?search={query}&per-page={max_results}"
            response = requests.get(url, timeout=10)
            
            if response.status_code != 200:
                print(f"OpenAlex failed: {response.status_code}")
                return []
                
            data = response.json()
            results = []
            
            for work in data.get("results", []):
                title = work.get("display_name", "No Title")
                
                # Reconstruct abstract from inverted index
                abstract_inverted_index = work.get("abstract_inverted_index")
                summary = "No abstract available."
                
                if abstract_inverted_index:
                    # Flatten the index: {word: [pos1, pos2]} -> [(pos1, word), (pos2, word)]
                    word_list = []
                    for word, positions in abstract_inverted_index.items():
                        for pos in positions:
                            word_list.append((pos, word))
                    
                    # Sort by position and join
                    word_list.sort()
                    summary = " ".join([word for _, word in word_list])
                
                results.append({
                    "title": title,
                    "summary": summary,
                    "source": "OpenAlex"
                })
                
            return results
            
        except Exception as e:
            print(f"OpenAlex error: {e}")
            return []
