import json
import os
import sys
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

API_URL = "https://api.tikwmapi.com/user/info"
USERNAME = "mrraffiks"
DATA_FILE = Path("data/tiktok-stats.json")
MAX_HISTORY = 1000


def fetch_profile(api_key: str) -> dict:
    query = urllib.parse.urlencode({"unique_id": USERNAME})
    request = urllib.request.Request(
        f"{API_URL}?{query}",
        headers={
            "x-tikwmapi-key": api_key,
            "Accept": "application/json",
            "User-Agent": "MrraffiksSiteStats/1.0",
        },
        method="GET",
    )
    try:
        with urllib.request.urlopen(request, timeout=25) as response:
            payload = json.loads(response.read().decode("utf-8"))
    except Exception as exc:
        raise RuntimeError(f"TikWM request failed: {exc}") from exc

    if payload.get("code") != 0:
        code = payload.get("code", "unknown")
        message = payload.get("msg", "Unknown API error")
        raise RuntimeError(f"TikWM API error {code}: {message}")

    data = payload.get("data") or {}
    user = data.get("user") or {}
    stats = data.get("stats") or {}
    if not user.get("uniqueId") or not user.get("id"):
        raise RuntimeError("TikWM response is missing profile identity")

    required = ("followerCount", "heartCount", "followingCount", "videoCount")
    missing = [key for key in required if stats.get(key) is None]
    if missing:
        raise RuntimeError("TikWM response is missing stats: " + ", ".join(missing))

    return {
        "user_id": str(user["id"]),
        "username": user.get("uniqueId", USERNAME),
        "nickname": user.get("nickname", USERNAME),
        "avatar": user.get("avatarMedium") or user.get("avatarThumb") or "",
        "bio": user.get("signature", ""),
        "verified": bool(user.get("verified", False)),
        "followers": int(stats["followerCount"]),
        "likes": int(stats["heartCount"]),
        "following": int(stats["followingCount"]),
        "videos": int(stats["videoCount"]),
    }


def main() -> None:
    api_key = os.environ.get("TIKWM_API_KEY", "").strip()
    if not api_key:
        raise RuntimeError("Missing repository secret: SEKRIT")

    profile = fetch_profile(api_key)
    now = datetime.now(timezone.utc).replace(microsecond=0).isoformat()

    DATA_FILE.parent.mkdir(parents=True, exist_ok=True)
    if DATA_FILE.exists():
        document = json.loads(DATA_FILE.read_text(encoding="utf-8"))
    else:
        document = {"username": USERNAME, "updated_at": None, "profile": {}, "history": []}

    snapshot = {
        "timestamp": now,
        "followers": profile["followers"],
        "likes": profile["likes"],
        "following": profile["following"],
        "videos": profile["videos"],
    }
    history = document.get("history") or []
    if not history or any(
        history[-1].get(key) != snapshot[key]
        for key in snapshot
        if key != "timestamp"
    ):
        history.append(snapshot)

    document["username"] = USERNAME
    document["updated_at"] = now
    document["profile"] = profile
    document["history"] = history[-MAX_HISTORY:]
    DATA_FILE.write_text(
        json.dumps(document, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    print(
        "Updated @%s: followers=%s likes=%s following=%s videos=%s; history=%s"
        % (
            USERNAME,
            profile["followers"],
            profile["likes"],
            profile["following"],
            profile["videos"],
            len(document["history"]),
        )
    )


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        print(f"ERROR: {error}", file=sys.stderr)
        sys.exit(1)
