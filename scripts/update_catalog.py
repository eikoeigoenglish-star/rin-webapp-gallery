#!/usr/bin/env python3
"""Collect public GitHub repository activity for Rin's Web Apps.

No external dependencies. The output distinguishes repo activity from dataset
commits, and records API failures rather than pretending old data is fresh.
"""
import argparse
import datetime as dt
import json
import os
import pathlib
import sys
import urllib.error
import urllib.parse
import urllib.request

OWNER = "eikoeigoenglish-star"
REPOSITORIES = [
    ("rin-japanese-history-1st-grade", "歴史能力検定1級日本史過去問", "history"),
    ("rin-japanese-history-2nd-grade", "歴史能力検定2級日本史過去問", "history"),
    ("rin-japanese-history-quiz", "日本史4択", "history"),
    ("rin-japanese-history-1st-grade-mock-exam", "歴史能力検定1級日本史模試", "history"),
    ("certified-travel-supervisor-qa", "国内旅行業務取扱管理者過去問", "certification"),
    ("kyoto-kentei", "京都検定2級過去問", "certification"),
    ("rin-ipa-exam", "IPA高度試験対策", "certification"),
    ("chainburst", "Chain Burst", "game"),
    ("forest-school", "森の学校", "game"),
    ("forest-school-express", "FOREST SCHOOL EXPRESS", "virtual-world"),
]
# Paths are probed separately. Last relevant commit is the newest among paths
# that exist. Inactive or missing paths are not marked as failures.
DATA_PATHS = ("data", "questions", "datasets", "content", "assets/data", "public/data", "questions.json")
API = "https://api.github.com"

class GitHubError(Exception):
    def __init__(self, status, message):
        self.status = status
        super().__init__(message)


def request_json(path, params=None, token=None, opener=None):
    url = API + path
    if params:
        url += "?" + urllib.parse.urlencode(params)
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "rin-webapp-gallery-catalog/1.0",
        "X-GitHub-Api-Version": "2022-11-28",
    }
    if token:
        headers["Authorization"] = "Bearer " + token
    req = urllib.request.Request(url, headers=headers)
    try:
        response = (opener or urllib.request.urlopen)(req, timeout=20)
        with response:
            return json.load(response)
    except urllib.error.HTTPError as exc:
        try:
            body = json.loads(exc.read().decode("utf-8"))
            message = body.get("message", str(exc))
        except (ValueError, UnicodeDecodeError):
            message = str(exc)
        raise GitHubError(exc.code, message) from exc
    except (urllib.error.URLError, TimeoutError, OSError, ValueError) as exc:
        raise GitHubError(None, str(exc)) from exc


def latest_commit(repo, token, path=None):
    params = {"per_page": 1}
    if path:
        params["path"] = path
    items = request_json(f"/repos/{OWNER}/{repo}/commits", params, token)
    if not isinstance(items, list):
        raise GitHubError(None, "Unexpected commits response")
    if not items:
        return None
    commit = items[0]
    return {"at": commit.get("commit", {}).get("committer", {}).get("date"),
            "sha": commit.get("sha", "")[:12]}


def fetch_one(repo, name, category, token):
    row = {"repo": repo, "name": name, "category": category,
           "repositoryUrl": f"https://github.com/{OWNER}/{repo}",
           "codeUpdatedAt": None, "dataUpdatedAt": None,
           "lastCommit": None, "dataPath": None,
           "status": "unavailable", "message": None}
    try:
        info = request_json(f"/repos/{OWNER}/{repo}", token=token)
        if info.get("private"):
            row["message"] = "Private repository: no public metadata"
            return row
        newest = latest_commit(repo, token)
        row["codeUpdatedAt"] = newest["at"] if newest else None
        row["lastCommit"] = newest["sha"] if newest else None
        row["status"] = "ok"
        for path in DATA_PATHS:
            try:
                commit = latest_commit(repo, token, path)
            except GitHubError as err:
                if err.status == 409:
                    continue
                row["status"] = "partial"
                row["message"] = "Data path check failed; date may be incomplete"
                continue
            if commit and commit["at"] and (not row["dataUpdatedAt"] or commit["at"] > row["dataUpdatedAt"]):
                row["dataUpdatedAt"] = commit["at"]
                row["dataPath"] = path
    except GitHubError as err:
        row["message"] = "GitHub API error: " + str(err)[:160]
    return row


def build_catalog(token=None, now=None):
    items = [fetch_one(*r, token) for r in REPOSITORIES]
    return {
        "schemaVersion": 1,
        "collectedAt": (now or dt.datetime.now(dt.timezone.utc)).isoformat(timespec="seconds").replace("+00:00", "Z"),
        "owner": OWNER,
        "definitions": {
            "codeUpdatedAt": "Date of most recent commit on the repository default branch, not the GitHub pushed_at timestamp",
            "dataUpdatedAt": "Most recent commit touching one of the configured candidate data directories; null if no such commit was found",
            "collectedAt": "Time at which metadata collection ran, not a source update date",
        },
        "apps": items,
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", default="data/catalog.json")
    parser.add_argument("--fail-on-errors", action="store_true")
    args = parser.parse_args()
    result = build_catalog(os.getenv("GH_CATALOG_TOKEN") or os.getenv("GITHUB_TOKEN"))
    output = pathlib.Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    for app in result["apps"]:
        print(f'{app["status"]:12} {app["repo"]:48} {app["codeUpdatedAt"] or "unknown"}')
    if args.fail_on_errors and any(a["status"] not in ("ok",) for a in result["apps"]):
        return 1
    return 0

if __name__ == "__main__":
    sys.exit(main())
