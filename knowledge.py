"""지식 쇼츠: 정해 둔 날짜의 낮 12:07 회차에 카드뉴스 대신 릴스로 게시.

python knowledge.py check     # 이번 실행이 지식 쇼츠 차례인지 확인 (today=true/false)
python knowledge.py publish   # 그날 영상을 게시하고 state/knowledge.json 에 기록

목록은 knowledge/schedule.json. "file" 은 만들어 둔 영상, "recipe" 는 게시 직전에 영상으로 만드는 대본+그림.
목록에 없는 날은 올리지 않는다. recipe 는 knowledge/studio/make.py 가 매일 새벽에 채운다.
"""
from __future__ import annotations

import json
import os
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).parent
PLAN = ROOT / "knowledge" / "schedule.json"
STATE = ROOT / "state" / "knowledge.json"
KST = timezone(timedelta(hours=9))


def target_date() -> str | None:
    """낮 예약 실행이면 오늘, 직접 실행에서 날짜를 넣었으면 그 날짜, 그 밖에는 None."""
    manual = os.environ.get("KNOWLEDGE_DATE", "").strip()
    if manual:
        return manual
    if os.environ.get("NOON", "").lower() == "true":
        return datetime.now(KST).strftime("%Y-%m-%d")
    return None


def find(date: str | None) -> dict | None:
    if not date or not PLAN.exists():
        return None
    return json.loads(PLAN.read_text("utf-8")).get(date)


def done() -> list[dict]:
    return json.loads(STATE.read_text("utf-8")) if STATE.exists() else []


def cmd_check() -> None:
    date = target_date()
    today = "true" if find(date) else "false"
    print(f"날짜 {date or '-'}: 지식 쇼츠 {'있음 (카드뉴스는 만들지 않음)' if today == 'true' else '없음'}")
    if os.environ.get("GITHUB_OUTPUT"):
        with open(os.environ["GITHUB_OUTPUT"], "a") as f:
            f.write(f"today={today}\n")


def cmd_publish() -> None:
    from cardnews import instagram, reel

    date = target_date()
    item = find(date)
    if not item:
        raise SystemExit(f"{date}: 목록에 없습니다.")
    history = done()
    if any(h["date"] == date for h in history):
        print(f"{date}: 이미 게시했습니다. 다시 올리지 않습니다.")
        return
    if item.get("recipe"):
        sys.path.insert(0, str(ROOT / "knowledge" / "studio"))
        from build import build

        video = build(ROOT / "knowledge" / item["recipe"], Path(os.environ.get("RUNNER_TEMP") or "/tmp") / f"{date}.mp4")
    else:
        video = ROOT / "knowledge" / item["file"]
    reel.check_video(video)
    if os.environ.get("DRY_RUN", "false").lower() == "true":
        print(f"[DRY_RUN] 게시하지 않고 끝냅니다. {date} {video.name} {video.stat().st_size:,}바이트")
        print(item["caption"])
        return
    media_id = instagram.publish_reel(video, item["caption"], True, item.get("thumb_ms"))
    history.append({"date": date, "file": item.get("file") or item["recipe"], "media_id": media_id,
                    "published": datetime.now(KST).isoformat()})
    STATE.parent.mkdir(exist_ok=True)
    STATE.write_text(json.dumps(history, ensure_ascii=False, indent=1), "utf-8")
    print("지식 쇼츠 게시 완료, media id:", media_id)


if __name__ == "__main__":
    {"check": cmd_check, "publish": cmd_publish}.get(sys.argv[1] if len(sys.argv) > 1 else "", lambda: sys.exit(__doc__))()
