import os
from dotenv import load_dotenv
from google import genai

from generation.prompts import build_prompt

load_dotenv()

class AnswerGenerator:
    def __init__(self):
        api_key = os.getenv("GEMINI_API_KEY")

        if not api_key: 
            raise ValueError("GEMINI_API_KEY is missing .Please check your .env file")

        
        self.client = genai.Client(
            api_key=api_key,
            http_options={"timeout": 30_000}  # milliseconds
        )
        self.model_name = "gemini-3.5-flash"


    def generate_answer(self, question: str, context: str) -> str:
        prompt = build_prompt(question,context)

        response = self.client.models.generate_content(            model=self.model_name,
            contents=prompt)

        
        if not response.text:
            raise ValueError("Gemini did not returned any Answer")

        return response.text.strip()