import argparse
from dotenv import load_dotenv
from ingestion.store import DocumentStore
from ingestion.edgar_client import EdgarClient
from ingestion.news_client import NewsClient
from ingestion.transcript_client import TranscriptClient
from ingestion.chunker import Chunker

load_dotenv()

def main():
    parser = argparse.ArgumentParser(description="Ingest documents for MarketGraph")
    parser.add_argument("--tickers", type=str, required=True, help="Comma-separated list of tickers (e.g., MSFT,AAPL)")
    parser.add_argument("--sources", type=str, default="edgar,news,transcripts", help="Comma-separated list of sources to ingest from")
    
    args = parser.parse_args()
    
    tickers = [t.strip().upper() for t in args.tickers.split(",")]
    sources = [s.strip().lower() for s in args.sources.split(",")]
    
    store = DocumentStore()
    chunker = Chunker(max_chunk_size=1500, overlap=200)
    
    print(f"Starting ingestion for tickers: {tickers}")
    print(f"Sources: {sources}")
    
    # Initialize clients based on selected sources
    edgar_client = EdgarClient() if "edgar" in sources else None
    news_client = NewsClient() if "news" in sources else None
    transcript_client = TranscriptClient() if "transcripts" in sources else None
    
    for ticker in tickers:
        print(f"\n--- Processing {ticker} ---")
        
        # 1. Fetch EDGAR filings
        if edgar_client:
            print(f"Fetching EDGAR filings for {ticker}...")
            filings_meta = edgar_client.fetch_recent_filings(ticker, forms=["10-K", "10-Q"], limit_per_form=1)
            for meta in filings_meta:
                # Check if we already have this document
                if store.document_exists(external_id=meta["external_id"]):
                    print(f"Skipping {meta['title']} (already exists)")
                    continue
                    
                print(f"Downloading text for {meta['title']}...")
                text = edgar_client.fetch_document_text(meta["url"])
                
                if not text:
                    continue
                    
                doc_id = store.insert_document(
                    ticker=ticker,
                    source_type=meta["source_type"],
                    raw_text=text,
                    external_id=meta["external_id"],
                    title=meta["title"],
                    published_at=meta["published_at"]
                )
                
                if doc_id:
                    print(f"Stored document {doc_id}. Chunking...")
                    chunks = chunker.chunk_document(text, source_type=meta["source_type"])
                    store.insert_chunks(doc_id, chunks)
                    print(f"Inserted {len(chunks)} chunks.")
                    
        # 2. Fetch News
        if news_client:
            print(f"Fetching recent news for {ticker}...")
            news_items = news_client.fetch_recent_news(ticker)
            for item in news_items:
                if store.document_exists(external_id=item["external_id"]):
                    print(f"Skipping news {item['title'][:30]}... (already exists)")
                    continue
                    
                doc_id = store.insert_document(
                    ticker=ticker,
                    source_type=item["source_type"],
                    raw_text=item["raw_text"],
                    external_id=item["external_id"],
                    title=item["title"],
                    published_at=item["published_at"]
                )
                
                if doc_id:
                    print(f"Stored news doc {doc_id}. Chunking...")
                    chunks = chunker.chunk_document(item["raw_text"], source_type=item["source_type"])
                    store.insert_chunks(doc_id, chunks)
                    
        # 3. Fetch Transcripts
        if transcript_client:
            print(f"Fetching transcripts for {ticker}...")
            transcripts = transcript_client.fetch_recent_transcripts(ticker, max_transcripts=1)
            for item in transcripts:
                if store.document_exists(external_id=item["external_id"]):
                    print(f"Skipping transcript {item['title']} (already exists)")
                    continue
                    
                doc_id = store.insert_document(
                    ticker=ticker,
                    source_type=item["source_type"],
                    raw_text=item["raw_text"],
                    external_id=item["external_id"],
                    title=item["title"],
                    published_at=item["published_at"]
                )
                
                if doc_id:
                    print(f"Stored transcript doc {doc_id}. Chunking...")
                    chunks = chunker.chunk_document(item["raw_text"], source_type=item["source_type"])
                    store.insert_chunks(doc_id, chunks)
                    
    print("\nIngestion complete.")

if __name__ == "__main__":
    main()
