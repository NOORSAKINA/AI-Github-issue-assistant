from pydantic import BaseModel
from typing import Optional, List

class AnalyzeRequest(BaseModel):
    repo_url: str
    issue_number: int
    github_token: Optional[str] = None
    model_name: Optional[str] = None

class AnalyzeResponse(BaseModel):
    summary: str
    type: str
    priority_score: str
    suggested_labels: List[str]
    potential_impact: str