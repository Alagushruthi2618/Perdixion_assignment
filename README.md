Predixion AI – Technical Coding Challenge

Author: Alagu Shruthi
Tech Stack: FastAPI · PostgreSQL · Python · AsyncIO · SQLAlchemy · LLM (Structured Output)

📌 Overview

This project implements an asynchronous AI backend pipeline that receives a raw call transcript, sends it to an LLM for structured extraction, saves the results into a PostgreSQL database, and returns the extracted insights via an API.

The system is production-oriented and demonstrates:

Clean backend architecture

FastAPI async design

PostgreSQL persistence

LLM-driven structured output

Proper JSON schema enforcement

End-to-end testing with sample Hinglish transcripts

🎯 Features
✔️ 1. /analyze_call API Endpoint

Accepts raw transcript text and returns:

Customer Intent

Sentiment

Action Required (true/false)

Summary

Database record ID

✔️ 2. Asynchronous LLM Pipeline

generate_insights(transcript)

Sends data to the LLM

Enforces strict JSON schema

Ensures consistent structure

✔️ 3. PostgreSQL Storage

Data is saved into call_records table with:

id

transcript

intent

sentiment

action_required

summary

created_at

✔️ 4. End-to-end Testing

A test_transcripts.py script sends 10 sample Hinglish transcripts and validates consistent extraction.

🗂️ Project Structure
AI_intern/
│── app.py                 # FastAPI app + API endpoints
│── llm_service.py         # LLM structured extraction logic
│── database.py            # Database engine + async session
│── models.py              # SQLAlchemy ORM models
│── schemas.py             # Pydantic schemas
│── test_transcripts.py    # Testing with sample transcripts
│── requirements.txt
│── README.md              # (this file)

🔧 Setup Instructions
1️⃣ Create Virtual Environment
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

2️⃣ Install Dependencies
pip install -r requirements.txt

3️⃣ Start PostgreSQL

Create database:

CREATE DATABASE insights;


Update your .env or connection string if needed.

4️⃣ Create Tables

Tables auto-create on FastAPI startup using SQLAlchemy.

5️⃣ Start the API Server
uvicorn app:app --reload


You should now have:

http://127.0.0.1:8000/docs

🧪 Testing the Pipeline
Run automated tests:
python test_transcripts.py


Sample output:

Transcript 1 results:
{
  "id": 2,
  "insights": {
    "customer_intent": "General Inquiry",
    "sentiment": "Neutral",
    "action_required": false,
    "summary": "..."
  }
}

Test manually via PowerShell:
Invoke-RestMethod -Uri "http://127.0.0.1:8000/analyze_call" `
-Method POST `
-body '{"transcript":"Agent: Hello, aapka EMI due hai."}' `
-ContentType "application/json"

🗃️ Database Verification

Open PostgreSQL:

psql -U postgres -d insights


Run query:

SELECT id, intent, sentiment, action_required, LEFT(summary, 150)
FROM call_records
ORDER BY id DESC
LIMIT 10;


⚠️ Note: Windows CMD/PowerShell cannot display some UTF-8 characters (like ₹).
If needed, replace them for display:

SELECT REPLACE(summary, '₹', 'Rs ') FROM call_records;

🎥 Demo Video Guide

Your demo video should include:

Running Uvicorn

Sending API requests (PowerShell or test script)

LLM response appearing in terminal

Database entries displayed in PostgreSQL

Explaining architecture briefly

This is enough to prove the entire pipeline works.

📌 Assumptions (as requested)

Any LLM with structured JSON output is acceptable (Gemini/Ollama/OpenAI).

For testing, a local model or mock can be used.

Schema-based validation ensures consistent output even without a “financial” dataset.
