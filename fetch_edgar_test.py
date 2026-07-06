import os
import requests
from bs4 import BeautifulSoup
from dotenv import load_dotenv

# Load environment variables from .env
load_dotenv()

USER_AGENT = os.getenv("SEC_USER_AGENT")

def fetch_10k_text(ticker: str) -> str:
    print(f"Starting fetch process for {ticker}...")
    headers = {"User-Agent": USER_AGENT}
    
    if not USER_AGENT:
        raise ValueError("SEC_USER_AGENT is not set in the .env file")

    # 1. Look up the CIK for the ticker
    tickers_url = "https://www.sec.gov/files/company_tickers.json"
    print("Fetching company tickers list...")
    resp = requests.get(tickers_url, headers=headers)
    resp.raise_for_status()
    
    tickers_data = resp.json()
    cik_str = None
    for entry in tickers_data.values():
        if entry["ticker"] == ticker.upper():
            cik_str = str(entry["cik_str"]).zfill(10)
            break
            
    if not cik_str:
        raise ValueError(f"Ticker {ticker} not found in SEC database.")
        
    print(f"Found CIK for {ticker}: {cik_str}")
    
    # 2. Get recent submissions for this CIK
    subs_url = f"https://data.sec.gov/submissions/CIK{cik_str}.json"
    print(f"Fetching recent submissions from {subs_url}...")
    subs_resp = requests.get(subs_url, headers=headers)
    subs_resp.raise_for_status()
    
    recent_filings = subs_resp.json()["filings"]["recent"]
    
    # 3. Find the most recent 10-K filing
    accession_number = None
    document_name = None
    for i, form in enumerate(recent_filings["form"]):
        if form == "10-K":
            accession_number = recent_filings["accessionNumber"][i].replace("-", "")
            document_name = recent_filings["primaryDocument"][i]
            break
            
    if not accession_number:
        raise ValueError(f"No 10-K found for {ticker}")
        
    print(f"Found latest 10-K: Accession {accession_number}, Document {document_name}")
    
    # 4. Fetch the actual 10-K document (HTML or text)
    doc_url = f"https://www.sec.gov/Archives/edgar/data/{int(cik_str)}/{accession_number}/{document_name}"
    print(f"Fetching actual document from: {doc_url}")
    
    doc_resp = requests.get(doc_url, headers=headers)
    doc_resp.raise_for_status()
    
    # 5. Extract text (using beautifulsoup4 to strip HTML tags)
    print("Parsing HTML and extracting text...")
    soup = BeautifulSoup(doc_resp.content, "html.parser")
    text = soup.get_text(separator="\n", strip=True)
    
    return text

if __name__ == "__main__":
    ticker_to_fetch = "MSFT"
    try:
        text = fetch_10k_text(ticker_to_fetch)
        print("\n--- Extracted Text Preview ---")
        print(text[:1500])
        print("...\n--- End Preview ---")
        print(f"\nSuccess! Total length: {len(text)} characters")
    except Exception as e:
        print(f"\nError: {e}")
