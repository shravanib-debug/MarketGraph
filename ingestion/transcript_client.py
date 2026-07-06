import os
import requests
from typing import List, Dict, Any

class TranscriptClient:
    def __init__(self):
        # We will use API Ninjas as our transcript source
        self.api_key = os.getenv("API_NINJAS_KEY")
        self.base_url = "https://api.api-ninjas.com/v1/earningstranscript"
        
    def fetch_recent_transcripts(self, ticker: str, max_transcripts: int = 2) -> List[Dict[str, Any]]:
        """
        Fetches recent earnings call transcripts for a given ticker.
        """
        if not self.api_key:
            print(f"Warning: API_NINJAS_KEY not set. Skipping transcript fetch for {ticker}.")
            return []
            
        headers = {
            "X-Api-Key": self.api_key
        }
        params = {
            "ticker": ticker
        }
        
        try:
            resp = requests.get(self.base_url, headers=headers, params=params)
            resp.raise_for_status()
            
            data = resp.json()
            
            # API Ninjas might return a dict or list
            if isinstance(data, dict):
                data = [data]
            elif not isinstance(data, list):
                print(f"Unexpected response format from API Ninjas for {ticker}")
                return []
                
            results = []
            
            # Limit to recent max_transcripts
            for transcript in data[:max_transcripts]:
                quarter = transcript.get("quarter", "")
                year = transcript.get("year", "")
                date_str = transcript.get("date", "")
                # Handle both 'transcript' and 'content' just in case
                content = transcript.get("transcript") or transcript.get("content", "")
                
                title = f"{ticker} Q{quarter} {year} Earnings Call Transcript"
                
                external_id = f"{ticker}_Q{quarter}_{year}"
                
                results.append({
                    "ticker": ticker.upper(),
                    "source_type": "transcript",
                    "external_id": external_id,
                    "title": title,
                    "published_at": date_str,
                    "url": None, 
                    "raw_text": content
                })
                
            return results
            
        except requests.exceptions.RequestException as e:
            print(f"Error fetching transcripts for {ticker}: {e}")
            return []
