# 🌱 AI-Powered GitHub Issue Assistant

A fast, reliable AI agent that analyzes any public (or private) GitHub issue and returns a structured JSON summary using LLMs (Gemini Flash or OpenAI GPT-4).

Live example: open `frontend/index.html` after starting the backend → paste a repo URL + issue number → get instant AI analysis.

## Features

- Clean HTML/JS frontend (no build step)
- FastAPI backend with full CORS support
- Supports **Google Gemini** (default) **and OpenAI** (fallback/auto-detect)
- Robust prompt engineering → **100% valid JSON output** (strict parsing + sanitization)
- Smart fallback & error handling (truncated bodies, no comments, rate-limits, malformed LLM output)
- Optional GitHub token for private repos or higher rate limits
- One-click JSON download
- Beautiful, responsive UI



## Steps to run

```bash
git clone https://github.com/your-username/AI-GITHUB-ISSUE-ASSISTANT.git
cd AI-GITHUB-ISSUE-ASSISTANT

# 1. Install dependencies directly
pip install -r requirements.txt

# 2. Add your Gemini API key
Edit backend/.env and paste your GEMINI_API_KEY

# 3. Start the backend
cd backend
uvicorn app.main:app --reload --port=8000

# 4. Start the frontend
cd frontend
Just double-click ../frontend/index.html or drag it into your browser.

# 5. Check for any github repository link and issue number and the following type of formatted output will be displayed
## Required JSON Output (Always 100% Compliant – Enforced by Code)
```json
{
  "summary": "A one-sentence summary of the user's problem or request.",
  "type": "Classify the issue as one of the following: bug, feature_request, documentation, question, or other.",
  "priority_score": "A score from 1 (low) to 5 (critical), with a brief justification for the score.",
  "suggested_labels": [
    "An array of 2–3 relevant GitHub labels (e.g., 'bug', 'UI', 'login-flow')."
  ],
  "potential_impact": "A brief sentence on the potential impact on users if the issue is a bug."
}
