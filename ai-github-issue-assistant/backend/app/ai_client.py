# backend/app/ai_client.py

import os
import json
import time
import logging
from typing import Dict, Any, Optional
from dotenv import load_dotenv

# Load .env from backend
load_dotenv(dotenv_path=os.path.join(os.path.dirname(__file__), "..", ".env"))

logger = logging.getLogger("ai_client")
logger.setLevel(logging.INFO)

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

openai = None
genai = None

# ---------- OPENAI ----------
if OPENAI_API_KEY:
    try:
        import openai as _openai
        _openai.api_key = OPENAI_API_KEY
        openai = _openai
        logger.info("OpenAI SDK loaded")
    except Exception as e:
        logger.warning("OpenAI load failed: %s", e)

# ---------- GEMINI ----------
if GEMINI_API_KEY:
    try:
        import google.generativeai as _genai
        try:
            _genai.configure(api_key=GEMINI_API_KEY)
        except Exception:
            pass
        genai = _genai
        logger.info("Gemini SDK loaded")
    except Exception as e:
        logger.warning("Gemini load failed: %s", e)


# ---------- STRICT PROMPT (PDF COMPLIANT) ----------
PROMPT_TEMPLATE = """
You are an AI GitHub Issue Assistant.

Analyze the GitHub issue below and return ONLY valid JSON.
No markdown. No explanation. No extra text.

ISSUE:
{issue_text}

Return JSON strictly in this format:

{{
  "summary": "One sentence summary of the issue",
  "type": "bug | feature_request | documentation | question | other",
  "priority_score": "Number from 1 (low) to 5 (critical) with justification",
  "suggested_labels": ["label1", "label2", "label3"],
  "potential_impact": "Explain impact on users if unresolved"
}}

Rules:
- Output JSON only
- Use exactly these keys
- type must be one of the allowed values
- priority_score must include a number 1–5
- labels must be GitHub-style tags
"""


VALID_TYPES = {"bug", "feature_request", "documentation", "question", "other"}


# ---------- JSON PARSER ----------
def parse_json_safely(text: str) -> Dict[str, Any]:
    text = (text or "").strip()

    # Try raw parse
    try:
        return json.loads(text)
    except Exception:
        pass

    # Remove ```json fences
    for fence in ["```json", "```"]:
        if text.startswith(fence):
            text = text.replace(fence, "").strip()

    # Extract first { }
    start = text.find("{")
    end = text.rfind("}")
    if start != -1 and end != -1:
        try:
            return json.loads(text[start:end+1])
        except Exception:
            pass

    # Fallback (never break API)
    return {
        "summary": "AI failed to return valid JSON",
        "type": "other",
        "priority_score": "5 - parsing failed",
        "suggested_labels": ["ai-error"],
        "potential_impact": "Model output malformed"
    }


# ---------- ENFORCE PDF FORMAT ----------
def sanitize_output(data: Dict[str, Any]) -> Dict[str, Any]:
    issue_type = str(data.get("type", "other")).strip().lower()
    if issue_type not in VALID_TYPES:
        issue_type = "other"

    labels = data.get("suggested_labels", [])
    if not isinstance(labels, list):
        labels = []
    labels = labels[:3] or ["needs-triage"]

    priority = str(data.get("priority_score", "")).strip()
    if not any(c.isdigit() for c in priority):
        priority = "3 - Medium priority"

    return {
        "summary": str(data.get("summary", "")).strip() or "No summary generated.",
        "type": issue_type,
        "priority_score": priority,
        "suggested_labels": labels,
        "potential_impact": str(data.get("potential_impact", "")).strip() or "Impact not provided."
    }


# ---------- GEMINI CALL ----------
def call_gemini(prompt: str, model: str):
    try:
        model_obj = genai.GenerativeModel(model)
        response = model_obj.generate_content(prompt)
        return response.text
    except Exception as e:
        logger.error("Gemini error: %s", e)
        return None



# ---------- MAIN ENTRY ----------
def analyze_issue_with_llm(issue_text: str, model: Optional[str] = None, retries: int = 2) -> Dict[str, Any]:
    prompt = PROMPT_TEMPLATE.format(issue_text=issue_text)
    use_model = model or "models/gemini-flash-latest"


    # ----- OpenAI -----
    if openai:
        logger.info("Using OpenAI")
        for _ in range(retries):
            try:
                resp = openai.ChatCompletion.create(
                    model=model or "gpt-4",
                    messages=[
                        {"role": "system", "content": "You ONLY return JSON."},
                        {"role": "user", "content": prompt},
                    ],
                    temperature=0.0,
                    max_tokens=800
                )
                raw = resp["choices"][0]["message"]["content"]
                return sanitize_output(parse_json_safely(raw))
            except Exception as e:
                logger.warning("OpenAI retry: %s", e)
                time.sleep(1)

        raise RuntimeError("OpenAI failed after retries")


    # ----- Gemini -----
    if genai:
        logger.info("Using Gemini")
        for _ in range(retries):
            text = call_gemini(prompt, use_model)
            if text:
                return sanitize_output(parse_json_safely(text))
            time.sleep(1)

        raise RuntimeError("Gemini failed after retries")


    raise RuntimeError("No LLM configured. Set GEMINI_API_KEY or OPENAI_API_KEY.")
