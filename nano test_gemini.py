
import os
import time
from dotenv import load_dotenv
from google import genai
from google.genai import errors

load_dotenv()

api_key = os.getenv("GEMINI_API_KEY")

if not api_key:
    print("API Key not found. Check your .env file.")

else:
    client = genai.Client(api_key=api_key)

    print("\nConnecting to Gemini AI...\n")

    for attempt in range(3):
        try:
            response = client.models.generate_content(
                model="gemini-3.5-flash-lite",
                contents="Explain Artificial Intelligence in simple English."
            )

            print("AI STUDY ASSISTANT")
            print("---------------------------")
            print(response.text)
            print("\nGemini connection successful!")
            break

        except errors.APIError as e:
            if e.code == 503 and attempt < 2:
                wait = 5 * (2 ** attempt)
                print(f"Server busy. Retrying in {wait} seconds...")
                time.sleep(wait)
            else:
                print("Gemini is temporarily unavailable.")
                print("Please try again later.")
                print("Error:", e)

        except Exception as e:
            print("Connection Error:", e)
            break

    client.close()

