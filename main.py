import logging
import os
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from groq import Groq
from pydantic import BaseModel

# 1. Load .env variables
load_dotenv()
API_KEY = os.getenv("GROQ_API_KEY")
MODEL_NAME = os.getenv("MODEL_NAME")
LOG_FILE = os.getenv("LOG_FILE")

# 2. Logging setup (File + Terminal)
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
    handlers=[
        logging.FileHandler(LOG_FILE, encoding="utf-8"),
        logging.StreamHandler(),
    ],
)
logger = logging.getLogger(__name__)

# 3. Check API key & initialize Groq client
if not API_KEY:
    logger.error("GROQ_API_KEY .env file mein missing hai!")
    raise ValueError("GROQ_API_KEY .env file mein missing hai!")

app = FastAPI(title="AI Scam & Fraud Checker")
client = Groq(api_key=API_KEY)


class MessageInput(BaseModel):
    message: str


@app.post("/check-scam")
def check_scam(data: MessageInput):
    logger.info(f"Checking message ({len(data.message)} chars) using {MODEL_NAME}")

    try:
        response = client.chat.completions.create(
            model=MODEL_NAME,
            temperature=0.0,
            messages=[
                {
                    "role": "system",
                    "content": (
                        "You are a cyber safety assistant for everyday users in Pakistan. "
                        "Analyze the message and reply in simple Roman Urdu with:\n"
                        "1. Status: (Safe / Suspicious / High Risk Scam)\n"
                        "2. Reason: (1-2 short lines explaining red flags)\n"
                        "3. Advice: (What the user should do next)"
                    ),
                },
                {"role": "user", "content": data.message},
            ],
        )

        result = response.choices[0].message.content
        logger.info(f"Analysis done | Result: {result.replace(chr(10), ' ')}")
        return {"analysis": result}

    except Exception as e:
        logger.error(f"LLM check failed: {e}")
        raise HTTPException(status_code=500, detail="Check failed. See log file.")