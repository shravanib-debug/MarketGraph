import os
import requests
import time
import trafilatura
from typing import List, Dict, Any, Optional
from datetime import datetime

class EdgarClient:
    def __init__(self):
        self.user_agent = os.getenv("SEC_USER_AGENT")
        if not self.user_agent:
            raise ValueError("SEC_USER_AGENT is not set in the environment.")
        self.headers = {"User-Agent": self.user_agent}
        self.last_request_time = 0.0
        
        # Cache for ticker to CIK mapping
        self._cik_map = {}

    def _rate_limit(self):
        # SEC limit is 10 requests per second. 
        # Wait at least 0.11 seconds between requests.
        now = time.time()
        elapsed = now - self.last_request_time
        if elapsed < 0.11:
            time.sleep(0.11 - elapsed)
        self.last_request_time = time.time()

    def _get(self, url: str) -> requests.Response:
        self._rate_limit()
        resp = requests.get(url, headers=self.headers)
        resp.raise_for_status()
        return resp

    def get_cik(self, ticker: str) -> str:
        if ticker in self._cik_map:
            return self._cik_map[ticker]
            
        if not self._cik_map:
            url = "https://www.sec.gov/files/company_tickers.json"
            resp = self._get(url)
            for entry in resp.json().values():
                self._cik_map[entry["ticker"]] = str(entry["cik_str"]).zfill(10)
                
        cik = self._cik_map.get(ticker.upper())
        if not cik:
            raise ValueError(f"Ticker {ticker} not found in SEC database.")
        return cik

    def fetch_recent_filings(self, ticker: str, forms: List[str] = ["10-K", "10-Q", "8-K", "4"], limit_per_form: int = 2) -> List[Dict[str, Any]]:
        cik = self.get_cik(ticker)
        url = f"https://data.sec.gov/submissions/CIK{cik}.json"
        
        try:
            resp = self._get(url)
        except requests.exceptions.HTTPError as e:
            print(f"Error fetching submissions for {ticker}: {e}")
            return []
            
        data = resp.json()
        recent = data.get("filings", {}).get("recent", {})
        
        if not recent:
            return []
            
        form_types = recent.get("form", [])
        accessions = recent.get("accessionNumber", [])
        documents = recent.get("primaryDocument", [])
        dates = recent.get("filingDate", [])
        
        results = []
        counts = {form: 0 for form in forms}
        
        for i, form in enumerate(form_types):
            if form in forms and counts[form] < limit_per_form:
                acc_num = accessions[i].replace("-", "")
                doc_name = documents[i]
                if not doc_name:
                    continue
                    
                doc_url = f"https://www.sec.gov/Archives/edgar/data/{int(cik)}/{acc_num}/{doc_name}"
                
                results.append({
                    "ticker": ticker.upper(),
                    "source_type": f"edgar_{form}",
                    "external_id": accessions[i],
                    "title": f"{ticker} {form} filed on {dates[i]}",
                    "published_at": dates[i],
                    "url": doc_url
                })
                counts[form] += 1
                
        return results

    def fetch_document_text(self, url: str) -> str:
        try:
            resp = self._get(url)
            # Parse XML/HTML with trafilatura
            text = trafilatura.extract(resp.content)
            if text is None:
                return ""
            return text
        except requests.exceptions.HTTPError as e:
            print(f"Error fetching document text from {url}: {e}")
            return ""
