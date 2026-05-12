import os
from google import genai
from dotenv import load_dotenv

def test_quota():
    load_dotenv()
    api_key = os.environ.get("GEMINI_API_KEY")
    client = genai.Client(api_key=api_key)
    
    models = ["gemini-2.0-flash", "gemini-flash-latest", "gemini-pro-latest"]
    
    for model in models:
        try:
            print(f"Testing {model}...")
            response = client.models.generate_content(
                model=model,
                contents="Hi, are you working?"
            )
            print(f" - {model}: SUCCESS")
        except Exception as e:
            print(f" - {model}: FAILED ({e})")

if __name__ == "__main__":
    test_quota()
