# backend/app/github_client.py
import requests

def fetch_issue_and_comments(repo_url: str, issue_number: int, token: str = None):
    # Extract owner/repo
    parts = repo_url.rstrip("/").split("/")
    owner, repo = parts[-2], parts[-1]

    headers = {"Accept": "application/vnd.github+json"}
    if token:
        headers["Authorization"] = f"token {token}"

    issue_url = f"https://api.github.com/repos/{owner}/{repo}/issues/{issue_number}"
    comments_url = f"https://api.github.com/repos/{owner}/{repo}/issues/{issue_number}/comments"

    issue_resp = requests.get(issue_url, headers=headers)
    comments_resp = requests.get(comments_url, headers=headers)

    if issue_resp.status_code != 200:
        raise Exception(f"GitHub Issue fetch failed: {issue_resp.text}")

    issue = issue_resp.json()
    comments = comments_resp.json() if comments_resp.status_code == 200 else []

    title = issue.get("title", "")
    body = issue.get("body") or ""

    comment_texts = [c.get("body", "") for c in comments if c.get("body")]

    return title, body, comment_texts
