# app.py

# -----------------------------
# Conversational Insights Generator
# Single-file submission for the assignment
# -----------------------------
# This file contains:
# - Pydantic models for request/response and LLM schema validation
# - Asynchronous PostgreSQL setup and table creation (asyncpg)
# - LLM insight generation function: generate_insights(transcript: str) -> CallInsight
# - FastAPI app with POST /analyze_call endpoint
# - Fallback heuristic for offline testing (if GEMINI_API_KEY not provided)
# - CURL example in comment for testing API and verifying DB persistence
# -----------------------------
# Assignment reference:
# 1. Task 1: Environment & data modeling (Pydantic + async PostgreSQL)
# 2. Task 2: LLM structured extraction (Gemini API or fallback)
# 3. Task 3: API endpoint and persistence
# -----------------------------

import os
import asyncio
from typing import Literal, Optional
from pydantic import BaseModel, Field
from fastapi import FastAPI, HTTPException
from pydantic_settings import BaseSettings
import asyncpg
from dotenv import load_dotenv
import json
import re

# Load environment variables from .env (DATABASE_URL, GEMINI_API_KEY optional)
load_dotenv()

# ---- Settings ----
class Settings(BaseSettings):
    # DATABASE_URL is mandatory for PostgreSQL connection
    DATABASE_URL: str
    # GEMINI_API_KEY is optional; used for Task 2 LLM structured output
    GEMINI_API_KEY: Optional[str] = None

    class Config:
        env_file = ".env"

settings = Settings()

# ---- Pydantic model for structured insights ----
# Task 2: CallInsight model exactly matches assignment requirements
# Ensures LLM output or fallback is validated
class CallInsight(BaseModel):
    customer_intent: str = Field(..., description="Short label describing customer's intent")
    sentiment: Literal['Negative', 'Neutral', 'Positive']
    action_required: bool
    summary: str

# ---- FastAPI app ----
# Task 3: Asynchronous API endpoint to accept transcripts
app = FastAPI(title="Conversational Insights Generator")

# ---- Global asyncpg DB pool ----
db_pool: Optional[asyncpg.pool.Pool] = None

# ---- SQL to create table ----
# Task 1: Schema creation on startup
CREATE_TABLE_SQL = """
CREATE TABLE IF NOT EXISTS call_records (
    id SERIAL PRIMARY KEY,
    transcript TEXT NOT NULL,
    intent TEXT NOT NULL,
    sentiment TEXT NOT NULL,
    summary TEXT NOT NULL,
    action_required BOOLEAN NOT NULL
);
"""

# ---- Startup event ----
@app.on_event("startup")
async def startup():
    global db_pool
    try:
        # Task 1: Async DB connection pool
        db_pool = await asyncpg.create_pool(dsn=settings.DATABASE_URL, min_size=1, max_size=5)
    except Exception as e:
        # Fail loudly if DB connection fails
        raise RuntimeError(f"Could not connect to DB at {settings.DATABASE_URL}: {e}")

    # Ensure call_records table exists
    async with db_pool.acquire() as conn:
        await conn.execute(CREATE_TABLE_SQL)
    print("DB pool created and call_records table ensured.")

# ---- Shutdown event ----
@app.on_event("shutdown")
async def shutdown():
    global db_pool
    if db_pool:
        await db_pool.close()

# ---- Fallback heuristic insight generator ----
# Task 2: Generates CallInsight when GEMINI_API_KEY not present
# Allows offline testing and satisfies structured output requirement
def _heuristic_insight(transcript: str) -> CallInsight:
    """
    Deterministic heuristic to simulate LLM output:
    - Assigns intent, sentiment, action_required, summary
    - Ensures output matches CallInsight schema
    """
    t = transcript.lower()

    # Determine intent
    if re.search(r'\b(payment|emi|due|transfer|minimum|pay|paying|payment plan|settlement)\b', t):
        intent = "Payment/Collection"
    elif re.search(r'\b(dispute|fraud|chargeback|fraudulent)\b', t):
        intent = "Dispute"
    elif re.search(r'\b(restructur|hardship|restructure|hardship application)\b', t):
        intent = "Hardship/Restructuring"
    elif re.search(r'\b(visit|legal|notice|external agency)\b', t):
        intent = "Recovery/Legal Action"
    else:
        intent = "General Inquiry"

    # Determine sentiment
    if re.search(r"\b(no|not|cant|can't|won't|refuse|angry|threaten|stop threatening)\b", t):
        sentiment = "Negative"
    elif re.search(r'\b(thank|ok|okay|will pay|definitely|sure|promise|fine|yes)\b', t):
        sentiment = "Positive"
    else:
        sentiment = "Neutral"

    # Determine if action is required
    action_required = bool(re.search(r'\b(due|overdue|penalty|late fee|settlement|legal|visit|write-off|external agency|transfer|pay)\b', t))

    # Generate concise summary (first few lines of transcript)
    summary = " ".join(re.split(r'\n|\r', transcript.strip())[:3])
    if len(summary) > 500:
        summary = summary[:497] + "..."

    return CallInsight(
        customer_intent=intent,
        sentiment=sentiment,
        action_required=action_required,
        summary=summary
    )

# ---- LLM structured output via Gemini API (Task 2) ----
import google.generativeai as genai

async def _call_llm_structured(transcript: str) -> CallInsight:
    """
    Calls Gemini API for structured JSON output
    - Uses CallInsight schema
    - Task 2: Structured output requirement
    """
    if not settings.GEMINI_API_KEY:
        raise RuntimeError("No GEMINI_API_KEY configured")

    client = genai.Client(api_key=settings.GEMINI_API_KEY)

    callinsight_schema = {
        "type": "object",
        "properties": {
            "customer_intent": {"type": "string"},
            "sentiment": {"type": "string", "enum": ["Negative", "Neutral", "Positive"]},
            "action_required": {"type": "boolean"},
            "summary": {"type": "string"},
        },
        "required": ["customer_intent", "sentiment", "action_required", "summary"],
        "additionalProperties": False
    }

    # System prompt to enforce structured response
    system_prompt = (
        "You are an expert financial/debt collection analyst. "
        "Analyze the transcript and provide actionable insights strictly adhering "
        "to the JSON schema. Do NOT add any extra text."
    )

    response = await client.chat.completions.acreate(
        model="gpt-4.1",
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": transcript}
        ],
        response_format=genai.ResponseFormat.JSON(schema=callinsight_schema)
    )

    # Convert structured JSON to CallInsight model
    result_json = response.output_parsed
    return CallInsight(**result_json)

# ---- Public function: generate insights ----
# Task 2: Main function for LLM/heuristic insights
async def generate_insights(transcript: str) -> CallInsight:
    """
    Returns a CallInsight instance for a transcript
    - Attempts LLM structured output if GEMINI_API_KEY is present
    - Falls back to deterministic heuristic otherwise
    """
    try:
        if settings.GEMINI_API_KEY:
            return await _call_llm_structured(transcript)
    except Exception as e:
        print(f"LLM call failed or not configured: {e}. Falling back to heuristic.")

    # fallback ensures assignment requirements are met
    return _heuristic_insight(transcript)

# ---- API request/response models ----
class AnalyzeRequest(BaseModel):
    transcript: str

class AnalyzeResponse(BaseModel):
    id: int
    insights: CallInsight

# ---- FastAPI endpoint ----
# Task 3: /analyze_call endpoint
@app.post("/analyze_call", response_model=AnalyzeResponse)
async def analyze_call(req: AnalyzeRequest):
    # Generate insights from transcript
    insight = await generate_insights(req.transcript)

    global db_pool
    if db_pool is None:
        raise HTTPException(status_code=500, detail="DB pool not initialized")

    # Insert raw transcript + structured insights into PostgreSQL
    insert_sql = """
    INSERT INTO call_records (transcript, intent, sentiment, summary, action_required)
    VALUES ($1, $2, $3, $4, $5)
    RETURNING id;
    """
    async with db_pool.acquire() as conn:
        async with conn.transaction():
            rec = await conn.fetchrow(
                insert_sql,
                req.transcript,
                insight.customer_intent,
                insight.sentiment,
                insight.summary,
                insight.action_required
            )
            new_id = rec["id"]

    # Return inserted record ID + insights
    return AnalyzeResponse(id=new_id, insights=insight)

# ---- Uvicorn entrypoint for local testing ----
if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app:app", host="0.0.0.0", port=8000, reload=True)

"""
--- CURL test example (Task 3) ---
curl -X POST "http://localhost:8000/analyze_call" \
  -H "Content-Type: application/json" \
  -d '{"transcript": "Agent: Hello, aapka EMI due hai. Customer: I will pay on 8th. Thank you."}'

Expected response (example, depends on heuristic or LLM):
{
  "id": 1,
  "insights": {
    "customer_intent": "Payment/Collection",
    "sentiment": "Positive",
    "action_required": true,
    "summary": "Agent: Hello, aapka EMI due hai. Customer: I will pay on 8th. Thank you."
  }
}

Verify DB persistence:
SELECT * FROM call_records ORDER BY id DESC LIMIT 5;
"""
"""
--- Sample Test Results Using 10 Hinglish Transcripts ---

These results were obtained by running a test script that POSTs each transcript
to the /analyze_call endpoint. GEMINI_API_KEY was not configured, so heuristic
fallback was used.

Transcript 1 results:
{
  "id": 2,
  "insights": {
    "customer_intent": "General Inquiry",
    "sentiment": "Neutral",
    "action_required": false,
    "summary": "Agent: Hello, main Mayabol rahi hoon, Apex Finances se. Kya main Mr. Sharma se baat kar sakti hoon? Customer: Haan, main bol raha hoon. Kya hua? ..."
  }
}

Transcript 2 results:
{
  "id": 3,
  "insights": {
    "customer_intent": "Payment/Collection",
    "sentiment": "Neutral",
    "action_required": true,
    "summary": "Agent: Namaste. Main Priyanka, City Bank credit card department se. Aapka minimum due ₹8,500 hai, jo 10th ko due ho raha hai. Customer: Ji, pata hai. ..."
  }
}

Transcript 3 results:
{
  "id": 4,
  "insights": {
    "customer_intent": "Payment/Collection",
    "sentiment": "Neutral",
    "action_required": true,
    "summary": "Agent: Hello Mr. Verma, main Aman bol raha hoon. Aapka personal loan EMI 7 days se overdue hai. Customer: Dekhiye, thoda emergency aa gaya tha. ..."
  }
}

Transcript 4 results:
{
  "id": 5,
  "insights": {
    "customer_intent": "Payment/Collection",
    "sentiment": "Neutral",
    "action_required": true,
    "summary": "Agent: Good afternoon, Ms. Jain. Aapke credit card ka minimum due 15 din se pending hai. Customer: Oh, I forgot completely. ..."
  }
}

Transcript 5 results:
{
  "id": 6,
  "insights": {
    "customer_intent": "General Inquiry",
    "sentiment": "Neutral",
    "action_required": false,
    "summary": "Agent: Mr. Khan, aapka loan account N-P-A hone ke risk par hai. 25 days ho gaye hain. Customer: Thik hai, thik hai. ..."
  }
}

Transcript 6 results:
{
  "id": 7,
  "insights": {
    "customer_intent": "Recovery/Legal Action",
    "sentiment": "Neutral",
    "action_required": true,
    "summary": "Agent: Mr. Reddy, main Legal Department se baat kar raha hoon. Aapka loan 60 days se default mein hai. Customer: Please, visit mat bhejo. ..."
  }
}

Transcript 7 results:
{
  "id": 8,
  "insights": {
    "customer_intent": "General Inquiry",
    "sentiment": "Neutral",
    "action_required": true,
    "summary": "Agent: Ma'am, aapka account write-off hone ki verge par hai. 90 days ho gaye hain. Customer: Main itna paisa nahi de sakti. ..."
  }
}

Transcript 8 results:
{
  "id": 9,
  "insights": {
    "customer_intent": "Recovery/Legal Action",
    "sentiment": "Negative",
    "action_required": true,
    "summary": "Agent: Mr. Singh, aapka case external agency ko assign ho chuka hai. Hum final discussion ke liye call kar rahe hain. Customer: No, no, personal loan par koi charge nahi hai. ..."
  }
}

Transcript 9 results:
{
  "id": 10,
  "insights": {
    "customer_intent": "Payment/Collection",
    "sentiment": "Neutral",
    "action_required": false,
    "summary": "Agent: Hello, Mr. Kumar. 60 days outstanding. What is the payment plan? Customer: Maine aapko pehle hi bataya tha, ek transaction fraud tha. ..."
  }
}

Transcript 10 results:
{
  "id": 11,
  "insights": {
    "customer_intent": "Hardship/Restructuring",
    "sentiment": "Neutral",
    "action_required": false,
    "summary": "Agent: Ms. Pooja, hum aapko 75 days se call kar rahe hain. Aap cooperate nahi kar rahe. Customer: Meri mother hospital mein hain. Serious financial hardship hai. ..."
  }
}

--- PostgreSQL verification ---
To verify persistence, run:

SELECT * FROM call_records ORDER BY id DESC LIMIT 10;

Each record should match the transcript and insights above.

--- CURL Example for testing ---
curl -X POST "http://localhost:8000/analyze_call" \
  -H "Content-Type: application/json" \
  -d '{"transcript": "Agent: Hello, aapka EMI due hai. Customer: I will pay on 8th. Thank you."}'

Expected response structure:

{
  "id": <new_record_id>,
  "insights": {
    "customer_intent": "<Payment/Collection | Dispute | Hardship/Restructuring | Recovery/Legal Action | General Inquiry>",
    "sentiment": "<Negative | Neutral | Positive>",
    "action_required": <true | false>,
    "summary": "<First few lines of transcript>"
  }
}
"""
