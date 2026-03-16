import os
import json
import logging
from dotenv import load_dotenv

logging.basicConfig(level=logging.DEBUG)

# Load env
base_dir = os.path.dirname(os.path.abspath(__file__))
env_path = os.path.join(base_dir, 'docker', '.env')
load_dotenv(dotenv_path=env_path)

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

try:
    from google import genai
    print("Using google-genai")
    client = genai.Client(api_key=GEMINI_API_KEY)
    
    # Try the old code that is failing
    print("Testing original method...")
    model = client.GenerativeModel("gemini-1.5-flash")
    print(model)
except Exception as e:
    print("Error (Original method):", type(e), e)

try:
    print("\nTesting new generate_content method...")
    response = client.models.generate_content(
        model="gemini-1.5-flash",
        contents="Hello, reply with {'status': 'ok'} as json.",
        config={"response_mime_type": "application/json"}
    )
    print("Response payload:", response.text)
except Exception as e:
    print("Error (New method):", type(e), e)
