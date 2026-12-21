"""Approval-gated compensating recovery for GitHub and GitLab.

Supported operations:
- Create a provider-side revert commit for an existing commit.
- Restore one file's content from a known historical commit into a target branch,
  creating a new commit (never rewriting branch history).

Tokens are read only from process environment. This is not a general rollback API:
deployments, databases, releases, issues, and other provider resources need their
own recovery adapters.
"""
from __future__ import annotations

import base64
import os
import re
from pathlib import PurePosixPath
from urllib.parse import quote

import httpx
import governance

SHA = re.compile(r"^(?:[0-9a-fA-F]{40}|[0-9a-fA-F]{64})$")
GITHUB_REPO = re.compile(r"^[A-Za-z0-9_.-]{1,100}/[A-Za-z0-9_.-]{1,100}$")


def _validate_branch(branch: str) -> str:
    branch = (branch or "").strip()
    if (not branch or len(branch) > 240 or branch.startswith("/") or branch.endswith("/") or
            ".." in branch or "@{" in branch or "\\" in branch or
            any(ord(c) < 32 or c in " ~^:?*[" for c in branch)):
        raise ValueError("Enter an exact valid target branch name.")
    return branch


def _validate_repo(provider: str, repository: str) -> str:
    repository = (repository or "").strip()
    if provider == "github":
        if not GITHUB_REPO.fullmatch(repository):
            raise ValueError("GitHub repository must use owner/repository format.")
    elif (not repository or len(repository) > 240 or repository.startswith("/") or
          ".." in repository or "\\" in repository or any(ord(c) < 32 for c in repository)):
        raise ValueError("GitLab project must be a namespace/project path, such as group/subgroup/project.")
    return repository


def _token(provider: str) -> str:
    names = ("GOKS_GITHUB_TOKEN", "GITHUB_TOKEN") if provider == "github" else ("GOKS_GITLAB_TOKEN", "GITLAB_TOKEN")
    token = next((os.getenv(name) for name in names if os.getenv(name)), None)
    if not token:
        label = "GOKS_GITHUB_TOKEN (or GITHUB_TOKEN)" if provider == "github" else "GOKS_GITLAB_TOKEN (or GITLAB_TOKEN)"
        raise ValueError(f"{provider.title()} recovery token is not configured. Set {label} in the app environment with repository write permission.")
    return token


def _provider_error(provider: str, response: httpx.Response, token: str) -> str:
    try:
        body = response.json()
        detail = body.get("message") or body.get("error") or body.get("error_description") or response.text[:300]
    except Exception:
        detail = response.text[:300]
    return str(detail).replace(token, "[redacted]")[:220]


async def revert_commit(provider: str, repository: str, commit_sha: str,
                        branch: str = "", confirmed: bool = False) -> dict:
    if confirmed is not True:
        raise ValueError("Explicit confirmation is required before creating a remote revert commit.")
    provider = (provider or "").strip().lower()
    if provider not in ("github", "gitlab"):
        raise ValueError("Provider must be GitHub or GitLab.")
    repository = _validate_repo(provider, repository)
    commit_sha = (commit_sha or "").strip()
    if not SHA.fullmatch(commit_sha):
        raise ValueError("Enter the full 40- or 64-character commit SHA.")
    branch = _validate_branch(branch) if provider == "gitlab" else (branch or "").strip()
    token = _token(provider)

    if provider == "github":
        url = f"https://api.github.com/repos/{repository}/commits/{commit_sha}/revert"
        headers = {"Authorization": f"Bearer {token}", "Accept": "application/vnd.github+json", "X-GitHub-Api-Version": "2022-11-28"}
        payload = {}
    else:
        url = f"https://gitlab.com/api/v4/projects/{quote(repository, safe='')}/repository/commits/{commit_sha}/revert"
        headers = {"PRIVATE-TOKEN": token}
        payload = {"branch": branch, "commit_message": f"Revert {commit_sha[:12]} via Goks recovery"}

    governance.audit("remote commit recovery requested", 5, "pending", {
        "provider": provider, "repository": repository, "commit_sha": commit_sha,
        "branch": branch or None, "method": "provider revert commit; no force-push"})
    try:
        async with httpx.AsyncClient(timeout=30, follow_redirects=False) as client:
            response = await client.post(url, headers=headers, json=payload)
    except httpx.HTTPError as exc:
        governance.audit("remote commit recovery failed", 5, "failed", {"provider": provider, "repository": repository, "commit_sha": commit_sha, "reason": str(exc)[:240]})
        raise ValueError("Could not reach the provider API. No remote recovery result was confirmed.") from exc
    if response.status_code not in (200, 201):
        detail = _provider_error(provider, response, token)
        governance.audit("remote commit recovery failed", 5, "failed", {"provider": provider, "repository": repository, "commit_sha": commit_sha, "http_status": response.status_code, "reason": detail})
        raise ValueError(f"{provider.title()} rejected the revert (HTTP {response.status_code}): {detail}")

    data = response.json()
    new_sha = (data.get("sha") or data.get("id")) if isinstance(data, dict) else None
    html_url = (data.get("html_url") or data.get("web_url")) if isinstance(data, dict) else None
    if not new_sha:
        governance.audit("remote commit recovery result unclear", 5, "warning", {"provider": provider, "repository": repository, "commit_sha": commit_sha, "http_status": response.status_code})
        raise ValueError("The provider accepted the request but did not return a recognizable revert commit SHA. Verify the repository before retrying.")
    result = {"status": "revert_commit_created", "provider": provider, "repository": repository,
              "reverted_commit": commit_sha, "revert_commit": new_sha, "branch": branch or None,
              "url": html_url, "note": "A new compensating commit was created. Existing history was not rewritten. Verify CI, deployment and any side effects outside Git."}
    governance.audit("remote commit recovery completed", 5, "success", result)
    return result


async def restore_file(provider: str, repository: str, file_path: str,
                       reference_commit_sha: str, target_branch: str,
                       confirmed: bool = False) -> dict:
    """Restore path contents from a historical commit by creating a new commit."""
    if confirmed is not True:
        raise ValueError("Explicit confirmation is required before restoring a remote file.")
    provider = (provider or "").strip().lower()
    if provider not in ("github", "gitlab"):
        raise ValueError("Provider must be GitHub or GitLab.")
    repository = _validate_repo(provider, repository)
    reference_commit_sha = (reference_commit_sha or "").strip()
    if not SHA.fullmatch(reference_commit_sha):
        raise ValueError("Enter the full historical 40- or 64-character commit SHA.")
    target_branch = _validate_branch(target_branch)
    file_path = (file_path or "").strip()
    parsed = PurePosixPath(file_path)
    if (not file_path or len(file_path) > 500 or parsed.is_absolute() or "\\" in file_path or
            any(part in ("", ".", "..") for part in parsed.parts) or any(ord(c) < 32 for c in file_path)):
        raise ValueError("Enter a safe repository-relative file path without '..' or absolute path segments.")
    encoded_path = quote(file_path, safe="/")
    token = _token(provider)

    if provider == "github":
        base = f"https://api.github.com/repos/{repository}/contents/{encoded_path}"
        headers = {"Authorization": f"Bearer {token}", "Accept": "application/vnd.github+json", "X-GitHub-Api-Version": "2022-11-28"}
    else:
        base = f"https://gitlab.com/api/v4/projects/{quote(repository, safe='')}/repository/files/{quote(file_path, safe='')}"
        headers = {"PRIVATE-TOKEN": token}

    audit_details = {"provider": provider, "repository": repository, "file_path": file_path,
                     "reference_commit_sha": reference_commit_sha, "target_branch": target_branch}
    governance.audit("remote file restore requested", 5, "pending", {**audit_details, "method": "restore historical file contents by new commit"})
    try:
        async with httpx.AsyncClient(timeout=30, follow_redirects=False) as client:
            historical = await client.get(base, headers=headers, params={"ref": reference_commit_sha})
            if historical.status_code != 200:
                detail = _provider_error(provider, historical, token)
                raise ValueError(f"Could not read the file at the historical commit (HTTP {historical.status_code}): {detail}")
            hist_data = historical.json()
            if not isinstance(hist_data, dict) or hist_data.get("type", "file") != "file" or "content" not in hist_data:
                raise ValueError("The provider did not return historical file content. Large or unsupported files may not be available through this API.")
            declared_size = hist_data.get("size")
            if isinstance(declared_size, int) and declared_size > 1024 * 1024:
                raise ValueError("This first remote file-restore adapter is limited to files up to 1 MB. Use a commit revert for larger changes.")
            content_b64 = re.sub(r"\s+", "", str(hist_data["content"]))
            if not content_b64 and declared_size not in (None, 0):
                raise ValueError("The provider did not include historical file bytes. Large or unsupported file content cannot be restored with this adapter.")
            try:
                raw = base64.b64decode(content_b64, validate=True)
            except Exception as exc:
                raise ValueError("The provider returned malformed historical file content; no remote write was attempted.") from exc
            # Empty historical files are valid. Keep requests bounded and avoid
            # endpoint-specific large-file ambiguity.
            if len(raw) > 1024 * 1024:
                raise ValueError("This first remote file-restore adapter is limited to files up to 1 MB. Use a commit revert for larger changes.")

            if provider == "github":
                current = await client.get(base, headers=headers, params={"ref": target_branch})
                current_sha = None
                if current.status_code == 200:
                    current_sha = (current.json() or {}).get("sha")
                    if not current_sha:
                        raise ValueError("Could not identify the current file version on the target branch; refusing to overwrite it.")
                elif current.status_code != 404:
                    detail = _provider_error(provider, current, token)
                    raise ValueError(f"Could not inspect the current target file (HTTP {current.status_code}): {detail}")
                payload = {"message": f"Restore {file_path} from {reference_commit_sha[:12]} via Goks", "content": base64.b64encode(raw).decode("ascii"), "branch": target_branch}
                if current_sha:
                    payload["sha"] = current_sha
                response = await client.put(base, headers=headers, json=payload)
                if response.status_code not in (200, 201):
                    detail = _provider_error(provider, response, token)
                    raise ValueError(f"GitHub rejected the file restore (HTTP {response.status_code}): {detail}")
                result_data = response.json()
                commit_data = result_data.get("commit") or {}
                new_sha = commit_data.get("sha")
                html_url = commit_data.get("html_url") or (result_data.get("content") or {}).get("html_url")
            else:
                current = await client.get(base, headers=headers, params={"ref": target_branch})
                if current.status_code == 200:
                    method = client.put
                elif current.status_code == 404:
                    method = client.post
                else:
                    detail = _provider_error(provider, current, token)
                    raise ValueError(f"Could not inspect the current target file (HTTP {current.status_code}): {detail}")
                payload = {"branch": target_branch, "content": content_b64, "encoding": "base64",
                           "commit_message": f"Restore {file_path} from {reference_commit_sha[:12]} via Goks"}
                response = await method(base, headers=headers, json=payload)
                if response.status_code not in (200, 201):
                    detail = _provider_error(provider, response, token)
                    raise ValueError(f"GitLab rejected the file restore (HTTP {response.status_code}): {detail}")
                result_data = response.json()
                new_sha = result_data.get("commit_id")
                html_url = result_data.get("web_url")
    except httpx.HTTPError as exc:
        governance.audit("remote file restore failed", 5, "failed", {**audit_details, "reason": str(exc)[:220]})
        raise ValueError("Could not reach the provider API. No remote restore result was confirmed.") from exc
    except ValueError as exc:
        governance.audit("remote file restore failed", 5, "failed", {**audit_details, "reason": str(exc)[:220]})
        raise

    if not new_sha:
        governance.audit("remote file restore result unclear", 5, "warning", audit_details)
        raise ValueError("The provider response did not include a recognizable new commit SHA. Verify the branch before retrying.")
    result = {"status": "file_restored_by_new_commit", "provider": provider, "repository": repository,
              "file_path": file_path, "reference_commit_sha": reference_commit_sha,
              "target_branch": target_branch, "restore_commit": new_sha, "url": html_url,
              "note": "The file now has the content from the historical commit through a new commit. Existing branch history was not rewritten. Verify CI and dependent behaviour."}
    governance.audit("remote file restore completed", 5, "success", result)
    return result
