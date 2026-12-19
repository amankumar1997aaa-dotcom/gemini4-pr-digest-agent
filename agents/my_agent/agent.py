from .extra_tools import (get_pr_details, get_open_issues, get_repo_health, find_stale_prs, save_digest_report)
import requests
from google.adk.agents import Agent


def get_open_prs(repo: str) -> dict:
    """Lists open pull requests for a public GitHub repo.

    Args:
        repo: Repository as 'owner/name', for example 'google/adk-python'.

    Returns:
        A dict with status and a list of open PRs (number, title, author, url).
    """
    r = requests.get(
        f"https://api.github.com/repos/{repo}/pulls",
        params={"state": "open", "per_page": 10},
        timeout=15,
    )
    if r.status_code != 200:
        return {"status": "error", "message": f"GitHub returned {r.status_code}"}
    prs = [
        {"number": p["number"], "title": p["title"],
         "author": p["user"]["login"], "url": p["html_url"]}
        for p in r.json()
    ]
    return {"status": "success", "prs": prs}


def get_pr_files(repo: str, number: int) -> dict:
    """Lists the files changed in one pull request.

    Args:
        repo: Repository as 'owner/name'.
        number: The pull request number.

    Returns:
        A dict with status and the changed files with additions and deletions.
    """
    r = requests.get(
        f"https://api.github.com/repos/{repo}/pulls/{number}/files",
        timeout=15,
    )
    if r.status_code != 200:
        return {"status": "error", "message": f"GitHub returned {r.status_code}"}
    files = [
        {"file": f["filename"], "added": f["additions"], "removed": f["deletions"]}
        for f in r.json()[:30]
    ]
    return {"status": "success", "files": files}


root_agent = Agent(
    name="my_agent",
    model="gemini-4-hydrogen",
    description="Monday morning PR digest agent for engineering teams.",
    instruction=(
        "You are a Monday morning assistant for engineering teams. "
        "When given a repo, call get_open_prs, then call get_pr_files for the "
        "most important PRs. Reply with a short digest: what each PR does, how "
        "big it is, who wrote it, and which ones to review first. Always "
        "include the PR links. For the top 3 PRs call get_pr_details and rank them by age, size, draft status and discussion. Format the reply as: Review first, Quick wins, Stale or drafts, Issues needing attention. Also call find_stale_prs and get_repo_health and add a Repo health section with CI status and the latest release. Include links. If a tool returns an error, say so plainly."
    ),
    tools=[get_open_prs, get_pr_files, get_pr_details, get_open_issues, get_repo_health, find_stale_prs, save_digest_report],
)
