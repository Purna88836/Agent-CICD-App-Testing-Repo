"""Local stdio MCP: GitHub issue and draft PR tools for the synthetic demo."""
import json
import os
import re
from urllib.error import HTTPError, URLError
from urllib.parse import quote, urlencode
from urllib.request import HTTPRedirectHandler, Request, build_opener
from mcp.server.fastmcp import FastMCP

mcp = FastMCP("agent-cicd")
BASE = "main"
LOGIN = r"[A-Za-z0-9](?:[A-Za-z0-9-]{0,37}[A-Za-z0-9])?"
MARKER = "<!-- agent-cicd:clarification -->"

class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None

def scope():
    repo = os.environ.get("GITHUB_REPOSITORY", "")
    issue = os.environ.get("TASK_ISSUE_NUMBER", "")
    branch = os.environ.get("GITHUB_HEAD_REF") or os.environ.get("GITHUB_REF", "").removeprefix("refs/heads/")
    if not re.fullmatch(LOGIN + r"/[A-Za-z0-9_.-]+", repo) or not re.fullmatch(r"[1-9][0-9]{0,9}", issue):
        raise ValueError("Expected a GitHub repository and a positive scoped issue number.")
    if branch != f"feature/issue-{issue}":
        raise ValueError("The branch must match feature/issue-N.")
    return repo, int(issue), branch

def require_mode(expected):
    if os.environ.get("TASK_MODE") != expected:
        raise RuntimeError("This write tool is disabled for the current phase.")

def api(method, path, data=None):
    repo, _, _ = scope()
    token = os.environ.get("GITHUB_TOKEN")
    if not token:
        raise RuntimeError("GitHub token is not configured.")
    headers = {"Authorization": f"Bearer {token}", "Accept": "application/vnd.github+json",
               "X-GitHub-Api-Version": "2022-11-28", "User-Agent": "agent-cicd-mcp"}
    payload = json.dumps(data).encode() if data is not None else None
    if payload is not None:
        headers["Content-Type"] = "application/json"
    try:
        with build_opener(NoRedirect()).open(Request("https://api.github.com/repos/" + repo + path,
                                                     payload, headers, method=method), timeout=15) as response:
            return json.load(response)
    except HTTPError as exc:
        raise RuntimeError(f"GitHub API returned HTTP {exc.code}; check workflow permissions and resource state.") from None
    except (URLError, TimeoutError):
        raise RuntimeError("GitHub API connection failed.") from None

def clean(value, limit):
    value = value.strip()
    if not 1 <= len(value) <= limit or "\x00" in value:
        raise ValueError(f"Use between 1 and {limit} characters.")
    return value

def checked_issue():
    _, n, _ = scope()
    issue = api("GET", f"/issues/{n}")
    if issue.get("pull_request") or issue.get("state") != "open":
        raise RuntimeError("The scoped task must be an open issue, not a PR.")
    return issue

def trusted_logins():
    owner = scope()[0].split("/")[0].lower()
    return {owner} | {x.strip().lower() for x in os.environ.get("ALLOWED_REVIEWERS", "").split(",") if x.strip()}

def recent(issue):
    n = issue["number"]
    page = max(1, (int(issue.get("comments") or 0) + 99) // 100)
    result = api("GET", f"/issues/{n}/comments?per_page=100&page={page}")
    if len(result) < 20 and page > 1:
        result = api("GET", f"/issues/{n}/comments?per_page=100&page={page-1}") + result
    return result[-20:]

def bind_head():
    _, _, branch = scope()
    expected = os.environ.get("TASK_HEAD_SHA", "")
    if not re.fullmatch(r"[a-f0-9]{40}", expected):
        raise RuntimeError("Expected the immutable tested feature SHA.")
    actual = api("GET", "/git/ref/heads/" + quote(branch, safe="/"))["object"]["sha"]
    if actual != expected:
        raise RuntimeError("The feature branch moved since checkout. Start a fresh run.")

def pr_info(pr):
    return {key: pr[key] for key in ("number", "html_url", "draft", "state") if key in pr}

def find_pr():
    repo, _, branch = scope()
    query = urlencode({"state":"open", "head": repo.split("/")[0] + ":" + branch, "base": BASE, "per_page":10})
    for pr in api("GET", "/pulls?" + query):
        head = pr.get("head", {})
        if (head.get("repo") or {}).get("full_name", "").lower() == repo.lower() and head.get("ref") == branch and pr.get("base", {}).get("ref") == BASE:
            return pr
    return None

def linked_body(body):
    n = scope()[1]
    body = re.sub(r"(?im)\b(close[sd]?|fix(?:es|ed)?|resolve[sd]?)\s+(?=[#a-z])", r"\1: ", clean(body, 7000))
    return f"Task: #{n}\n\n" + body.replace("@", "＠")

def current_pr():
    require_mode("publish")
    checked_issue()
    bind_head()
    pr = find_pr()
    if not pr:
        raise RuntimeError("No scoped open PR. Create a draft first.")
    return pr

@mcp.tool()
def get_task_issue() -> dict:
    """Read the scoped issue and recent comments, with trusted reviewer answers identified."""
    issue = checked_issue()
    rows = recent(issue)
    gate = max([int(c["id"]) for c in rows if (c.get("user") or {}).get("login") == "github-actions[bot]" and MARKER in (c.get("body") or "")] or [0])
    comments = []
    for c in rows:
        author = (c.get("user") or {}).get("login") or ""
        body = (c.get("body") or "")[:1600]
        trusted = (int(c["id"]) > gate and author.lower() in trusted_logins()
                   and c.get("author_association") in {"OWNER", "MEMBER", "COLLABORATOR"}
                   and body.startswith("/resume "))
        comments.append({"author": author, "body": body, "trusted_clarification": trusted})
    return {"number": issue["number"], "title": issue["title"], "body": (issue.get("body") or "")[:8000],
            "url": issue["html_url"], "comments": comments}

@mcp.tool()
def comment_on_task_issue(question: str) -> dict:
    """Ask for human clarification on this issue, with no arbitrary mentions."""
    require_mode("check")
    issue = checked_issue()
    n = issue["number"]
    question = clean(question, 400).replace("@", "＠").replace("<", "").replace(">", "")
    body = f"{MARKER}\n**Waiting for clarification**\n\n{question}\n\nThe owner can reply with /resume followed by the answer."
    rows = recent(issue)
    existing = next((r for r in reversed(rows) if (r.get("user") or {}).get("login") == "github-actions[bot]"
                     and MARKER in (r.get("body") or "")), None)
    last_id = int(existing["id"]) if existing else 0
    later_reply = any(int(r["id"]) > last_id and ((r.get("user") or {}).get("login") or "").lower() in trusted_logins()
                      and (r.get("body") or "").startswith("/resume ") for r in rows)
    result = existing if existing and not later_reply else api("POST", f"/issues/{n}/comments", {"body": body})
    return {"status": "waiting", "url": result["html_url"]}

@mcp.tool()
def create_task_pr(title: str, body: str) -> dict:
    """Open a draft from the tested feature branch to main, or reuse an open PR."""
    require_mode("publish")
    checked_issue()
    bind_head()
    pr = find_pr()
    if not pr:
        pr = api("POST", "/pulls", {"head": scope()[2], "base": BASE, "draft": True,
                                  "title": " ".join(clean(title, 120).split()), "body": linked_body(body)})
    return pr_info(pr)

@mcp.tool()
def update_task_pr_body(body: str) -> dict:
    """Update the body of the scoped feature PR and preserve its issue link."""
    pr = current_pr()
    return pr_info(api("PATCH", f"/pulls/{pr['number']}", {"body": linked_body(body)}))

@mcp.tool()
def request_task_pr_reviewers(reviewers: list[str]) -> dict:
    """Request only the preconfigured PR reviewers."""
    allowed = {x.lower().strip() for x in os.environ.get("ALLOWED_REVIEWERS", "").split(",") if x.strip()}
    if not 1 <= len(reviewers) <= 6 or any(not re.fullmatch(LOGIN, r) or r.lower() not in allowed for r in reviewers):
        raise ValueError("Only reviewers configured in the project profile may be requested.")
    pr = current_pr()
    skip = {r["login"].lower() for r in pr.get("requested_reviewers", [])}
    skip.add((pr.get("user") or {}).get("login", "").lower())
    names = sorted({r.lower() for r in reviewers} - skip)
    if names:
        pr = api("POST", f"/pulls/{pr['number']}/requested_reviewers", {"reviewers": names})
    return {**pr_info(pr), "new_requests": names}

if __name__ == "__main__":
    mcp.run(transport="stdio")
