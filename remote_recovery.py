"""Approval-gated compensating recovery for GitHub and GitLab commits.

Uses fixed provider API hosts and tokens supplied only through process environment.
It never force-pushes or rewrites existing branch history.
"""
from __future__ import annotations
import os, re
from urllib.parse import quote
import httpx
import governance

SHA = re.compile(r"^(?:[0-9a-fA-F]{40}|[0-9a-fA-F]{64})$")
GITHUB_REPO = re.compile(r"^[A-Za-z0-9_.-]{1,100}/[A-Za-z0-9_.-]{1,100}$")

async def revert_commit(provider: str, repository: str, commit_sha: str, branch: str = "", confirmed: bool = False) -> dict:
    if confirmed is not True: raise ValueError("Explicit confirmation is required before creating a remote revert commit.")
    provider = (provider or "").strip().lower()
    repository = (repository or "").strip()
    commit_sha = (commit_sha or "").strip()
    branch = (branch or "").strip()
    if not SHA.fullmatch(commit_sha): raise ValueError("Enter the full 40- or 64-character commit SHA.")
    if provider == "github":
        if not GITHUB_REPO.fullmatch(repository): raise ValueError("GitHub repository must use owner/repository format.")
        token = os.getenv("GOKS_GITHUB_TOKEN") or os.getenv("GITHUB_TOKEN")
        if not token: raise ValueError("GitHub recovery token is not configured. Set GOKS_GITHUB_TOKEN (or GITHUB_TOKEN) in the app environment with repository contents write permission.")
        url = f"https://api.github.com/repos/{repository}/commits/{commit_sha}/revert"
        headers = {"Authorization": f"Bearer {token}", "Accept": "application/vnd.github+json", "X-GitHub-Api-Version": "2022-11-28"}
        payload = {}
    elif provider == "gitlab":
        if not repository or len(repository)>240 or repository.startswith("/") or ".." in repository:
            raise ValueError("GitLab project must be a namespace/project path, such as group/subgroup/project.")
        if not branch or len(branch)>240 or branch.startswith("-") or ".." in branch or "\\" in branch or any(ord(c)<32 for c in branch):
            raise ValueError("Enter the exact target branch for the GitLab revert.")
        token = os.getenv("GOKS_GITLAB_TOKEN") or os.getenv("GITLAB_TOKEN")
        if not token: raise ValueError("GitLab recovery token is not configured. Set GOKS_GITLAB_TOKEN (or GITLAB_TOKEN) in the app environment with repository write permission.")
        project_id = quote(repository, safe="")
        url = f"https://gitlab.com/api/v4/projects/{project_id}/repository/commits/{commit_sha}/revert"
        headers = {"PRIVATE-TOKEN": token}
        payload = {"branch": branch, "commit_message": f"Revert {commit_sha[:12]} via Goks recovery"}
    else:
        raise ValueError("Provider must be GitHub or GitLab.")

    governance.audit("remote commit recovery requested", 5, "pending", {"provider":provider,"repository":repository,"commit_sha":commit_sha,"branch":branch or None,"method":"provider revert commit; no force-push"})
    try:
        async with httpx.AsyncClient(timeout=30, follow_redirects=False) as client:
            response = await client.post(url, headers=headers, json=payload)
    except httpx.HTTPError as exc:
        governance.audit("remote commit recovery failed",5,"failed",{"provider":provider,"repository":repository,"commit_sha":commit_sha,"reason":str(exc)[:240]})
        raise ValueError("Could not reach the provider API. No remote recovery result was confirmed.") from exc
    if response.status_code not in (200, 201):
        try: detail = response.json().get("message") or response.json().get("error") or response.text[:300]
        except Exception: detail = response.text[:300]
        detail = str(detail).replace(token, "[redacted]")
        governance.audit("remote commit recovery failed",5,"failed",{"provider":provider,"repository":repository,"commit_sha":commit_sha,"http_status":response.status_code,"reason":detail[:240]})
        raise ValueError(f"{provider.title()} rejected the revert (HTTP {response.status_code}): {detail[:220]}")
    data = response.json()
    new_sha = (data.get("sha") or data.get("id")) if isinstance(data, dict) else None
    html_url = (data.get("html_url") or data.get("web_url")) if isinstance(data, dict) else None
    if not new_sha:
        governance.audit("remote commit recovery result unclear",5,"warning",{"provider":provider,"repository":repository,"commit_sha":commit_sha,"http_status":response.status_code})
        raise ValueError("The provider accepted the request but did not return a recognizable revert commit SHA. Verify the repository before retrying.")
    result = {"status":"revert_commit_created","provider":provider,"repository":repository,"reverted_commit":commit_sha,"revert_commit":new_sha,"branch":branch or None,"url":html_url,"note":"A new compensating commit was created. Existing history was not rewritten. Verify CI, deployment and any side effects outside Git."}
    governance.audit("remote commit recovery completed",5,"success",result)
    return result
