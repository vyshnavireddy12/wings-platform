import os
from google import genai
from dotenv import load_dotenv

def list_models():
    load_dotenv()
    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        print("GEMINI_API_KEY not found.")
        return
    
    client = genai.Client(api_key=api_key)
    print("Available Models:")
    for m in client.models.list():
        print(f" - {m.name}")

if __name__ == "__main__":
    list_models()
