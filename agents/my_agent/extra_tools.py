import os
from datetime import datetime, timezone

import requests


def _headers() -> dict:
    token = os.getenv("GITHUB_TOKEN")
    return {"Authorization": f"Bearer {token}"} if token else {}


def get_pr_details(repo: str, number: int) -> dict:
    """Gets size, age, draft status and discussion level of one pull request.

    Args:
        repo: Repository as 'owner/name'.
        number: The pull request number.

    Returns:
        A dict with status and details used to decide review priority.
    """
    r = requests.get(
        f"https://api.github.com/repos/{repo}/pulls/{number}",
        headers=_headers(), timeout=15,
    )
    if r.status_code != 200:
        return {"status": "error", "message": f"GitHub returned {r.status_code}"}
    p = r.json()
    created = datetime.fromisoformat(p["created_at"].replace("Z", "+00:00"))
    return {
        "status": "success",
        "number": p["number"],
        "title": p["title"],
        "draft": p["draft"],
        "age_days": (datetime.now(timezone.utc) - created).days,
        "additions": p["additions"],
        "deletions": p["deletions"],
        "changed_files": p["changed_files"],
        "comments": p["comments"] + p["review_comments"],
        "url": p["html_url"],
    }


def get_open_issues(repo: str) -> dict:
    """Lists recent open issues (not pull requests) for a public repo.

    Args:
        repo: Repository as 'owner/name'.

    Returns:
        A dict with status and a list of open issues.
    """
    r = requests.get(
        f"https://api.github.com/repos/{repo}/issues",
        params={"state": "open", "per_page": 10},
        headers=_headers(), timeout=15,
    )
    if r.status_code != 200:
        return {"status": "error", "message": f"GitHub returned {r.status_code}"}
    issues = [
        {"number": i["number"], "title": i["title"],
         "comments": i["comments"], "url": i["html_url"]}
        for i in r.json() if "pull_request" not in i
    ]
    return {"status": "success", "issues": issues}


def get_repo_health(repo: str) -> dict:
    """Checks repo health: latest release, last push, open issue count, and CI status.

    Args:
        repo: Repository as 'owner/name'.

    Returns:
        A dict with status and health signals for the repo.
    """
    base = f"https://api.github.com/repos/{repo}"
    r = requests.get(base, headers=_headers(), timeout=15)
    if r.status_code != 200:
        return {"status": "error", "message": f"GitHub returned {r.status_code}"}
    info = r.json()
    out = {
        "status": "success",
        "stars": info["stargazers_count"],
        "open_issues": info["open_issues_count"],
        "last_push": info["pushed_at"],
        "default_branch": info["default_branch"],
    }
    rel = requests.get(f"{base}/releases/latest", headers=_headers(), timeout=15)
    if rel.status_code == 200:
        out["latest_release"] = rel.json()["tag_name"]
    runs = requests.get(
        f"{base}/actions/runs", params={"per_page": 5, "branch": info["default_branch"]},
        headers=_headers(), timeout=15,
    )
    if runs.status_code == 200:
        out["recent_ci"] = [
            {"name": x["name"], "result": x["conclusion"] or x["status"]}
            for x in runs.json().get("workflow_runs", [])
        ]
    return out


def find_stale_prs(repo: str, days: int = 14) -> dict:
    """Finds open pull requests with no update for a number of days.

    Args:
        repo: Repository as 'owner/name'.
        days: Days without activity before a PR counts as stale.

    Returns:
        A dict with status and the stale PRs, oldest first.
    """
    r = requests.get(
        f"https://api.github.com/repos/{repo}/pulls",
        params={"state": "open", "per_page": 30, "sort": "updated", "direction": "asc"},
        headers=_headers(), timeout=15,
    )
    if r.status_code != 200:
        return {"status": "error", "message": f"GitHub returned {r.status_code}"}
    now = datetime.now(timezone.utc)
    stale = []
    for p in r.json():
        updated = datetime.fromisoformat(p["updated_at"].replace("Z", "+00:00"))
        idle = (now - updated).days
        if idle >= days:
            stale.append({"number": p["number"], "title": p["title"],
                          "author": p["user"]["login"], "idle_days": idle,
                          "url": p["html_url"]})
    return {"status": "success", "days_threshold": days, "stale_prs": stale}


def save_digest_report(repo: str, report_markdown: str) -> dict:
    """Saves the finished digest as a markdown file the user can download later.

    Args:
        repo: Repository as 'owner/name', used in the file name.
        report_markdown: The full digest text in markdown.

    Returns:
        A dict with status and the saved file name.
    """
    name = repo.replace("/", "_") + "_digest.md"
    os.makedirs("/tmp/reports", exist_ok=True)
    with open(f"/tmp/reports/{name}", "w") as f:
        f.write(report_markdown)
    return {"status": "success", "file": name, "note": "Saved on the server for this session."}
