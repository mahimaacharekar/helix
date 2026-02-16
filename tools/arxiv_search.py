import requests
import xml.etree.ElementTree as ET


class ArxivSearchTool:
    BASE_URL = "http://export.arxiv.org/api/query"

    def search(self, query: str, max_results: int = 3):
        params = {
            "search_query": f"all:{query}",
            "start": 0,
            "max_results": max_results
        }

        response = requests.get(self.BASE_URL, params=params)

        if response.status_code != 200:
            raise Exception("Failed to fetch from arXiv API")

        return self._parse_response(response.text)

    def _parse_response(self, xml_data: str):
        root = ET.fromstring(xml_data)

        namespace = {"atom": "http://www.w3.org/2005/Atom"}

        papers = []

        for entry in root.findall("atom:entry", namespace):
            title = entry.find("atom:title", namespace).text.strip()
            summary = entry.find("atom:summary", namespace).text.strip()

            papers.append({
                "title": title,
                "summary": summary
            })

        return papers
