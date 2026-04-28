import os
import google.generativeai as genai
from dotenv import load_dotenv

load_dotenv()
api_key = os.getenv("GEMINI_API_KEY")
print(f"API Key found: {api_key[:10]}...{api_key[-5:] if api_key else 'None'}")

if api_key:
    genai.configure(api_key=api_key)
    try:
        model = genai.GenerativeModel('gemini-3-flash-preview')
        response = model.generate_content("Say hello")
        print("Success:", response.text)
    except Exception as e:
        print("Error:", str(e))
else:
    print("No API Key found in environment.")
