from google import genai
from agent.config import env

client = genai.Client(api_key=env("GEMINI_API_KEY", required=True))
for model in client.models.list():
    print(model.name, "-", model.display_name if hasattr(model, 'display_name') else '')