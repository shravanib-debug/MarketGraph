import os
import requests
import trafilatura
from typing import List, Dict, Any

class NewsClient:
    def __init__(self):
        self.api_key = os.getenv("NEWS_API_KEY")
        self.base_url = "https://newsapi.org/v2/everything"
        
    def fetch_recent_news(self, query: str, days_back: int = 7, max_articles: int = 5) -> List[Dict[str, Any]]:
        """
        Fetches recent news articles mentioning a specific company/query.
        """
        if not self.api_key:
            print(f"Warning: NEWS_API_KEY not set. Skipping news fetch for {query}.")
            return []
            
        params = {
            "q": query,
            "apiKey": self.api_key,
            "language": "en",
            "sortBy": "publishedAt",
            "pageSize": max_articles
        }
        
        try:
            resp = requests.get(self.base_url, params=params)
            resp.raise_for_status()
            data = resp.json()
            
            articles = data.get("articles", [])
            results = []
            
            for article in articles:
                if article.get("title") and article.get("url"):
                    url = article.get("url", "")
                    title = article.get("title", "")
                    
                    # Scrape the actual URL using trafilatura instead of using truncated content
                    downloaded = trafilatura.fetch_url(url)
                    extracted_text = trafilatura.extract(downloaded) if downloaded else None
                    
                    if not extracted_text:
                        # Fallback to truncated content if scraping fails
                        extracted_text = article.get("content", "")
                    
                    results.append({
                        "ticker": query, # Using query as ticker for simplicity
                        "source_type": "news",
                        "external_id": url,
                        "title": title,
                        "published_at": article.get("publishedAt", ""),
                        "url": url,
                        "raw_text": f"{title}\n\n{extracted_text}"
                    })
                    
            return results
            
        except requests.exceptions.RequestException as e:
            print(f"Error fetching news for {query}: {e}")
            return []
