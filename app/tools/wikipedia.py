import requests
from langchain.tools import tool


@tool
def wikipedia_search(query: str) -> str:
    """
    Search Wikipedia for factual information.
    Returns relevant information with source citations.
    """

    url = "https://en.wikipedia.org/w/api.php"

    params = {
        "action": "query",
        "generator": "search",
        "gsrsearch": query,
        "gsrlimit": 3,
        "prop": "extracts|info",
        "exintro": True,
        "explaintext": True,
        "exchars": 1000,
        "inprop": "url",
        "format": "json"
    }

    headers = {
        "User-Agent": "SmartAIAssistant/1.0"
    }

    try:
        response = requests.get(
            url,
            params=params,
            headers=headers,
            timeout=10
        )

        response.raise_for_status()

        data = response.json()

        pages = data.get("query", {}).get("pages", {})

        if not pages:
            return "No Wikipedia results found."

        results = []

        for page in sorted(
            pages.values(),
            key=lambda p: p.get("index", 999)
        ):

            results.append(
                f"""
                Title: {page.get('title')}

                Information:
                {page.get('extract', 'No information available')}

                Citation:
                {page.get('fullurl', 'Source URL unavailable')}
                """
            )

        return "\n".join(results)

    except requests.RequestException as e:
        return f"Wikipedia API error: {str(e)}"