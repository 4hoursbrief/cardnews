"""릴스 댓글에 '링크'가 있으면 그 사람에게 제품 링크를 DM으로 한 번 보냄.

- 인스타 '비공개 답장'(댓글 1개당 DM 1통, 댓글 후 7일 안) 기능을 씀
- 몇 분마다 최근 7일 릴스의 댓글을 확인 (앱 검수가 필요 없는 방식)
- 공개 저장소라서 댓글 내용·작성자는 기록에 남기지 않음
"""
from __future__ import annotations

import json
import os
import re
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parent.parent
REELS = ROOT / "state" / "reels.json"
DONE = Path(os.environ.get("DM_STATE", ROOT / ".dm_state" / "done.json"))
KEYWORDS = [k.strip() for k in os.environ.get("DM_KEYWORDS", "링크,정보,구매").split(",") if k.strip()]
DRY = os.environ.get("DRY_RUN", "false") == "true"
MAX_SEND = 60
AD = "[광고] 이 메시지는 쿠팡 파트너스 활동의 일환으로, 이에 따른 일정액의 수수료를 제공받습니다."
REPLY = os.environ.get("DM_PUBLIC_REPLY", "DM으로 보내드렸어요 😊")


def base() -> str:
    tok = os.environ["IG_ACCESS_TOKEN"]
    return f"https://{'graph.instagram.com' if tok.startswith('IG') else 'graph.facebook.com'}/v25.0"


def call(method: str, path: str, **kw) -> tuple[int, dict]:
    headers = {"Authorization": f"Bearer {os.environ['IG_ACCESS_TOKEN']}"}
    r = requests.request(method, f"{base()}/{path}", headers=headers, timeout=30, **kw)
    try:
        return r.status_code, r.json()
    except ValueError:
        return r.status_code, {}


def wants_link(text: str) -> bool:
    t = re.sub(r"\s+", "", text or "")
    return any(k in t for k in KEYWORDS)


def dm_text(item: dict) -> str:
    return (f"{AD}\n\n요청하신 제품 링크예요 😊\n{item['name']}\n{item['link']}\n\n"
            "가격과 옵션은 바뀔 수 있으니 구매 전 상품 페이지를 꼭 확인해 주세요.")


def comments(media_id: str) -> list[dict]:
    out, params = [], {"fields": "id,text,timestamp,username", "limit": 50}
    path = f"{media_id}/comments"
    for _ in range(4):
        s, d = call("GET", path, params=params)
        if s != 200:
            print(f"댓글 읽기 실패 ({s}): {str(d.get('error', {}).get('message', ''))[:120]}")
            break
        out += d.get("data", [])
        nxt = (d.get("paging") or {}).get("cursors", {}).get("after")
        if not nxt or not (d.get("paging") or {}).get("next"):
            break
        params = {**params, "after": nxt}
    return out


def main() -> None:
    user = os.environ["IG_USER_ID"]
    now = datetime.now(timezone.utc)
    reels = [r for r in json.loads(REELS.read_text("utf-8"))
             if r.get("media_id") and now - datetime.fromisoformat(r["published"]) < timedelta(days=7, hours=12)]
    done = set(json.loads(DONE.read_text("utf-8"))) if DONE.exists() else set()
    s, me = call("GET", user, params={"fields": "username"})
    mine = (me.get("username") or "").lower()
    seen = asked = sent = failed = 0
    for item in reels:
        for c in comments(item["media_id"]):
            seen += 1
            if c["id"] in done or (c.get("username") or "").lower() == mine:
                continue
            ts = datetime.strptime(c["timestamp"], "%Y-%m-%dT%H:%M:%S%z")
            if now - ts > timedelta(days=7) or not wants_link(c.get("text", "")):
                continue
            asked += 1
            if DRY or sent >= MAX_SEND:
                continue
            s, d = call("POST", f"{user}/messages",
                        json={"recipient": {"comment_id": c["id"]}, "message": {"text": dm_text(item)}})
            if s == 200 and d.get("message_id"):
                sent += 1
                done.add(c["id"])
                call("POST", f"{c['id']}/replies", data={"message": REPLY})
            else:
                failed += 1
                msg = str(d.get("error", {}).get("message", ""))[:150]
                print(f"DM 실패 ({s}): {msg}")
                if re.search(r"already|이미|only one|single", msg, re.I):
                    done.add(c["id"])
    DONE.parent.mkdir(parents=True, exist_ok=True)
    DONE.write_text(json.dumps(sorted(done)), "utf-8")
    print(f"확인한 릴스 {len(reels)}개, 댓글 {seen}개, 링크 요청 {asked}개, DM 보냄 {sent}개, 실패 {failed}개" + (" (시험 실행: 보내지 않음)" if DRY else ""))
    if failed and not sent:
        sys.exit(1)


if __name__ == "__main__":
    main()
