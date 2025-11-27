# backend/app/main.py

import os
import logging
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv
from typing import Any, Dict, List

from app.github_client import fetch_issue_and_comments
from app.ai_client import analyze_issue_with_llm
from app.schemas import AnalyzeRequest, AnalyzeResponse

# ----- LOAD ENV -----
load_dotenv(dotenv_path=os.path.join(os.path.dirname(__file__), "..", ".env"))

# ----- LOGGING -----
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("issue-assistant")

# ----- APP -----
app = FastAPI(title="AI-Powered GitHub Issue Assistant")

# ----- CORS -----
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

VALID_TYPES = {"bug", "feature_request", "documentation", "question", "other"}

def prepare_issue_text(title: str, body: str, comments: List[str]) -> str:
    comments_text = "\n\n".join(comments) if comments else "No comments."
    combined = f"""Title: {title}

Body:
{body}

Comments:
{comments_text}
"""

    # Optional trim for safety
    if len(combined) > 30000:
        combined = combined[:30000] + "\n[TRUNCATED]"
    return combined


@app.post("/analyze", response_model=AnalyzeResponse)
async def analyze(req: AnalyzeRequest):
    """
    Accepts:
    {
      "repo_url": "...",
      "issue_number": 1,
      "github_token": "...",
      "model_name": "optional"
    }
    """

    # ----- FETCH ISSUE -----
    try:
        title, body, comments = fetch_issue_and_comments(req.repo_url, req.issue_number, req.github_token)
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"GitHub error: {e}")

    # ----- PREPARE PROMPT DATA -----
    issue_text = prepare_issue_text(title, body, comments)

    # ----- CALL AI -----
    try:
        raw_result: Dict[str, Any] = analyze_issue_with_llm(issue_text, model=req.model_name)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"LLM Error: {e}")

    # ----- STRICT NORMALIZATION (PDF COMPLIANT) -----
    try:
        issue_type = str(raw_result.get("type", "other")).strip().lower()
        if issue_type not in VALID_TYPES:
            issue_type = "other"

        priority = str(raw_result.get("priority_score", "")).strip()
        if not any(x.isdigit() for x in priority):
            priority = "3 - Medium priority (default)"

        labels = raw_result.get("suggested_labels", [])
        if not isinstance(labels, list):
            labels = []
        labels = labels[:3] or ["needs-review"]

        normalized = {
            "summary": str(raw_result.get("summary", "")).strip() or "No summary generated.",
            "type": issue_type,
            "priority_score": priority,
            "suggested_labels": labels,
            "potential_impact": str(raw_result.get("potential_impact", "")).strip() or "Impact not specified.",
        }

        # Hard fail if summary missing
        if not normalized["summary"]:
            raise ValueError("Summary missing")

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Invalid AI Output: {e}")

    return normalized


# ----- LOCAL DEV RUNNER -----
if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=True)
