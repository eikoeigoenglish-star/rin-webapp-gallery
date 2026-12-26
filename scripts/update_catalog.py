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
import re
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
DATA_PATHS = ("data", "questions", "datasets", "content")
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
    if not items:
        return None
    commit = items[0]
    return {"at": commit.get("commit", {}).get("committer", {}).get("date"),
            "sha": commit.get("sha", "")[:12]}



# Count only real quiz/exam items. Supporting manifests, source mappings and
# metadata JSON must not be included in question totals.
STUDY_REPOS = {
    "rin-japanese-history-1st-grade",
    "rin-japanese-history-2nd-grade",
    "rin-japanese-history-quiz",
    "rin-japanese-history-1st-grade-mock-exam",
    "certified-travel-supervisor-qa",
    "kyoto-kentei",
    "rin-ipa-exam",
}


def read_remote_json(repo, branch, path):
    """Read large public JSON directly instead of GitHub Contents API's size limit."""
    encoded_branch = urllib.parse.quote(branch, safe="")
    encoded_path = urllib.parse.quote(path, safe="/")
    url = f"https://raw.githubusercontent.com/{OWNER}/{repo}/{encoded_branch}/{encoded_path}"
    req = urllib.request.Request(url, headers={"User-Agent": "rin-webapp-gallery-catalog/1.1"})
    try:
        with urllib.request.urlopen(req, timeout=40) as response:
            return json.load(response)
    except urllib.error.HTTPError as exc:
        raise GitHubError(exc.code, f"Dataset fetch failed ({path}): HTTP {exc.code}") from exc
    except (urllib.error.URLError, TimeoutError, OSError, ValueError) as exc:
        raise GitHubError(None, f"Dataset fetch failed ({path}): {exc}") from exc


def list_data_files(repo, token):
    listing = request_json(f"/repos/{OWNER}/{repo}/contents/data", token=token)
    if not isinstance(listing, list):
        raise GitHubError(None, "Expected data directory listing")
    return sorted(x["name"] for x in listing if x.get("type") == "file")


def items_in(payload, key="questions"):
    result = payload if isinstance(payload, list) else payload.get(key)
    if not isinstance(result, list):
        raise GitHubError(None, f"Expected question list: {key}")
    return result


def coverage_years(items, field="year"):
    years = sorted({int(q[field]) for q in items if isinstance(q, dict)
                    and str(q.get(field, "")).isdigit()})
    if not years:
        return None
    if len(years) == 1:
        return f"{years[0]}年度"
    # Count distinct years to avoid implying missing years are included.
    return f"{years[0]}〜{years[-1]}年度（{len(years)}年度分）"


def collect_study_stats(repo, branch, token):
    """Returns actual question count + compact scope; raises on missing/invalid data."""
    load = lambda path: read_remote_json(repo, branch, path)
    if repo in ("rin-japanese-history-1st-grade", "rin-japanese-history-2nd-grade"):
        questions = items_in(load("data/questions.json"))
        return {"questionCount": len(questions), "coverage": coverage_years(questions, "exam")}
    if repo == "rin-japanese-history-quiz":
        names = [n for n in list_data_files(repo, token) if re.fullmatch(r"\d{2}-question-[\w-]+\.json", n)]
        if not names:
            raise GitHubError(None, "No quiz question files found")
        total = sum(len(items_in(load(f"data/{n}"))) for n in names)
        return {"questionCount": total, "coverage": "古代・中世・近世・近現代"}
    if repo == "rin-japanese-history-1st-grade-mock-exam":
        names = [n for n in list_data_files(repo, token) if re.fullmatch(r"mock\d{3}\.json", n)]
        if not names:
            raise GitHubError(None, "No mock exam files found")
        count = sum(len(items_in(load(f"data/{n}"))) for n in names)
        core = items_in(load("data/rekiken_core_250.json"), "items")
        count += len(core)
        return {"questionCount": count, "coverage": f"模試{len(names)}回・日本史コア{len(core)}問"}
    if repo == "certified-travel-supervisor-qa":
        questions = items_in(load("data/questions.json"))
        return {"questionCount": len(questions), "coverage": coverage_years(questions)}
    if repo == "kyoto-kentei":
        past = items_in(load("data/questions.json"))
        theme = items_in(load("data/theme-2026-toyotomi.json"))
        names = [n for n in list_data_files(repo, token) if re.fullmatch(r"mock-2026-\d{2}\.json", n)]
        mocks = sum(len(items_in(load(f"data/{n}"))) for n in names)
        rounds = len({q.get("exam") for q in past if isinstance(q, dict)})
        return {"questionCount": len(past) + len(theme) + mocks,
                "coverage": f"過去問{rounds}回・2026年公開テーマ・模試{len(names)}回"}
    if repo == "rin-ipa-exam":
        a1 = items_in(load("data/a1/questions.json"))
        sc_a2 = items_in(load("data/sc-a2/questions.json"))
        da_a2 = items_in(load("data/pd-ai-a2/questions.json"))
        sc_manifest = load("data/sc-b/manifest.json")
        sc_paths = [x["questionsUrl"] for x in sc_manifest.get("available", [])]
        sc_b_count = sum(len(items_in(load(f"data/sc-b/{path}"))) for path in sc_paths)
        vocab_manifest = load("data/sc-vocab/manifest.json")
        vocab_paths = [x["questionsUrl"] for x in vocab_manifest.get("sets", [])]
        vocab_count = sum(len(items_in(load(f"data/sc-vocab/{path}"))) for path in vocab_paths)
        count = sum(map(len, (a1, sc_a2, da_a2))) + sc_b_count + vocab_count
        years = coverage_years(a1 + sc_a2)
        return {"questionCount": count,
                "coverage": f"A-1/A-2（{years}）・SC B・用語記述"}
    raise GitHubError(None, f"Study repository has no data mapping: {repo}")


def fetch_one(repo, name, category, token):
    row = {"repo": repo, "name": name, "category": category,
           "repositoryUrl": f"https://github.com/{OWNER}/{repo}",
           "codeUpdatedAt": None, "dataUpdatedAt": None,
           "lastCommit": None, "dataPath": None,
           "status": "unavailable", "message": None,
           "questionCount": None, "coverage": None}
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
        if repo in STUDY_REPOS:
            try:
                stats = collect_study_stats(repo, info.get("default_branch", "main"), token)
                row.update(stats)
            except GitHubError as err:
                # Avoid displaying a plausible but incomplete total.
                row["status"] = "partial"
                row["message"] = "Question metadata unavailable: " + str(err)[:120]
    except GitHubError as err:
        row["message"] = "GitHub API error: " + str(err)[:160]
    return row


def build_catalog(token=None, now=None):
    items = [fetch_one(*r, token) for r in REPOSITORIES]
    return {
        "schemaVersion": 2,
        "collectedAt": (now or dt.datetime.now(dt.timezone.utc)).isoformat(timespec="seconds").replace("+00:00", "Z"),
        "owner": OWNER,
        "definitions": {
            "codeUpdatedAt": "Date of most recent commit on the repository default branch, not the GitHub pushed_at timestamp",
            "dataUpdatedAt": "Most recent commit touching one of the configured candidate data directories; null if no such commit was found",
            "collectedAt": "Time at which metadata collection ran, not a source update date",
            "questionCount": "Count of actual question records in configured study datasets, including mock and writing items when supplied",
            "coverage": "Dataset scope derived from source year/round metadata; not a claim of complete consecutive years",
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
