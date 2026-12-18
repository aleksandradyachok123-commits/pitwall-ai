import os
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()

client = OpenAI(
    api_key=os.getenv("XAI_API_KEY"),
    base_url="https://api.grok.com/v1"
)

response = client.responses.create(
    model="grok-4.7",
    input="""
    You are a Formula 1 race engineer.
    Introduce yourself in one short sentence.
    """
)

print(response.output_text)