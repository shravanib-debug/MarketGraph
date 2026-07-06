import os
from dotenv import load_dotenv
from openai import OpenAI

# Load environment variables from .env
load_dotenv()

# Check for API key
api_key = os.getenv("OPENROUTER_API_KEY")
if not api_key or api_key == "your_openrouter_api_key_here":
    raise ValueError("Please set your OPENROUTER_API_KEY in the .env file")

# We use the official OpenAI client but point its base URL to OpenRouter
client = OpenAI(
  base_url="https://openrouter.ai/api/v1",
  api_key=api_key,
)

def extract_entities(text_chunk: str):
    print("Sending chunk to LLM via OpenRouter...")
    
    # Using gemini-2.5-flash as a fast default, but you can change this to 
    # anthropic/claude-3-haiku, openai/gpt-4o-mini, etc. depending on your preferences.
    model = "google/gemini-2.5-flash"
    
    response = client.chat.completions.create(
        model=model,
        max_tokens=300,
        messages=[
            {
                "role": "system", 
                "content": "Extract all company names and their mentioned locations or product associations from the text. Return ONLY a valid JSON array of objects, like [{'company': '...', 'location': '...', 'product': '...'}]."
            },
            {
                "role": "user", 
                "content": f"Text chunk:\n\n{text_chunk}"
            }
        ]
    )
    
    return response.choices[0].message.content

if __name__ == "__main__":
    # A dummy text chunk to test the extraction logic
    sample_text = """
    Microsoft Corporation (MSFT) is a technology company headquartered in Redmond, Washington. 
    It develops software products like Windows and Office. In 2016, Microsoft acquired LinkedIn, 
    a professional networking platform based in Sunnyvale, California. Later, they invested heavily 
    in OpenAI, the creator of ChatGPT, located in San Francisco.
    """
    
    print("Text to analyze:")
    print(sample_text)
    print("-" * 30)
    
    try:
        result = extract_entities(sample_text)
        print("\n--- LLM Extraction Result ---")
        print(result)
        print("--- End Result ---")
        print("\nSuccess! LLM extraction is working.")
    except Exception as e:
        print(f"\nError calling LLM: {e}")
