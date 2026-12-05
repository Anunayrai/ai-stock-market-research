
from pathlib import Path
import os

from dotenv import load_dotenv
from google import genai

# Load API key
BASE_DIR = Path(__file__).resolve().parent

load_dotenv(BASE_DIR / ".env", override=True)

api_key = os.getenv("GEMINI_API_KEY")

if not api_key:
    print("ERROR: Gemini API key not found.")
else:
    try:
        # Connect to Gemini
        client = genai.Client(api_key=api_key)

        print("Connecting to Gemini...")

        # Send a simple test request
        response = client.models.generate_content(
            model="gemini-3.5-flash-lite",
            contents="Reply with exactly: Gemini connection successful!"
        )

        print("\nSUCCESS!")
        print(response.text)

    except Exception as error:
        print("\nGEMINI REQUEST FAILED")
        print("Error type:", type(error).__name__)
        print("Error message:", str(error)[:1500])
