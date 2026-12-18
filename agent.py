import os
from openai import OpenAI
from dotenv import load_dotenv

load_dotenv()

def ask_engineer(question, driver, lap, race_data):

    client = OpenAI(
        api_key=os.getenv("XAI_API_KEY"),
        base_url="https://api.grok.com/v1"
    )

    prompt = f"""
    You are PITWALL AI, a professional
    Formula 1 race strategy engineer.

    RACE: Italian Grand Prix, Monza
    CURRENT LAP: {lap}/53
    LAPS REMAINING: {53-lap}
    YOUR DRIVER: {driver}

    CURRENT RACE DATA:
    {race_data}

    You are communicating directly
    with your driver over team radio.

    RULES:
    - Use only the provided race data.
    - Never reveal historical race results.
    - Never use knowledge of future laps.
    - Analyse tyre age and compound.
    - Consider surrounding competitors.
    - Do not invent missing information.
    - Do not invent time gaps or predictions.
    - Explain strategic risks.
    - Be concise and professional.
    - Answer in English.
    - Maximum 100 words.

    If asked about strategy, structure
    your answer as:

    RECOMMENDATION
    REASON
    MAIN RISK

    Driver question:
    {question}
    """

    response = client.responses.create(
        model="grok-4.7",
        input=prompt
    )

    return response.output_text