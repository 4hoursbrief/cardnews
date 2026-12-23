"""카드뉴스 자동화 실행 파일.

python main.py generate   # 주제 고르기 -> 문구 작성 -> 이미지 생성 (posts/<시각>/)
python main.py publish    # 생성된 이미지를 인스타그램에 게시
python main.py whoami     # 인스타 토큰/계정 확인
python main.py refresh-token  # 장기 토큰 갱신 (새 토큰을 표준출력으로)
"""
from __future__ import annotations

import json
import os
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).parent
STATE = ROOT / "state" / "posted.json"
PENDING = ROOT / "state" / "pending.json"
REEL = ROOT / "out" / "reel.mp4"  # 저장소에 올리지 않는 작업용 파일
REELS_ON = os.environ.get("REELS", "true").lower() != "false"
# 슬라이드(캐러셀) 게시는 끔: 카드뉴스는 릴스 탭에만 올리고 프로필 격자에는 안 보이게. 다시 올리려면 CARDS=true
CARDS_ON = os.environ.get("CARDS", "false").lower() == "true"
KST = timezone(timedelta(hours=9))

# 제목에 이 단어가 있으면 아예 후보에서 뺌 (쉼표로 추가 가능)
BLOCK_WORDS = [
    w.strip()
    for w in os.environ.get(
        "BLOCK_WORDS", "숨진,사망,숨져,극단적 선택,자살,성범죄,성폭행,성추행,부고,별세,살해,시신"
    ).split(",")
    if w.strip()
]
# 제목에 이 단어가 있으면 정치 기사로 보고 건너뜀 (AI도 한 번 더 걸러냄)
POLITICS_WORDS = [
    w.strip()
    for w in os.environ.get(
        "POLITICS_WORDS",
        "대통령,대통령실,국회,의원,장관,총리,탄핵,여당,야당,與,野,尹,李,민주당,국민의힘,"
        "조국혁신당,개혁신당,정당,청문회,선거,내란,비상계엄,계엄,검찰총장,대법원장,"
        "한동훈,이재명,윤석열,김건희,김혜경,특검,국정,여야",
    ).split(",")
    if w.strip()
]
MAX_TRIES = 8  # 상위 주제부터 몇 개까지 시도할지


def load_state() -> list[dict]:
    return json.loads(STATE.read_text("utf-8")) if STATE.exists() else []


def save_state(items: list[dict]) -> None:
    STATE.parent.mkdir(exist_ok=True)
    STATE.write_text(json.dumps(items[-300:], ensure_ascii=False, indent=1), "utf-8")


def already_posted(topic, history: list[dict]) -> bool:
    from cardnews.naver import similarity

    ids = {a.article_id for a in topic.articles}
    for h in history[-60:]:  # 최근 약 10일
        if ids & set(h.get("article_ids", [])):
            return True
        if similarity(topic.title, h.get("topic", "")) >= 0.35:
            return True
    return False


def cmd_generate() -> None:
    from cardnews import naver, photos, render, writer

    if PENDING.exists():
        print("이전에 게시하지 못한 카드가 있어 새로 만들지 않습니다:", PENDING)
        return

    history = load_state()
    topics = naver.group_topics(naver.fetch_ranking())
    candidates = [
        t for t in topics
        if not any(w in a.title for a in t.articles for w in BLOCK_WORDS + POLITICS_WORDS)
        and not already_posted(t, history)
    ]
    print(f"주제 {len(topics)}개 중 후보 {len(candidates)}개")

    for topic in candidates[:MAX_TRIES]:
        print(f"\n▶ 시도: {topic.title} (점수 {topic.score:.0f}, 언론사 {len(topic.presses)}곳)")
        arts = sorted(topic.articles, key=lambda a: a.rank)[:3]
        sources = []
        for a in arts:
            try:
                txt = naver.fetch_article_text(a.url)
            except Exception as e:  # noqa: BLE001
                print("  본문 가져오기 실패:", a.url, e)
                continue
            if len(txt) > 200:
                sources.append((a.press, txt))
        if not sources:
            print("  본문이 부족해 건너뜀")
            continue

        card = writer.write_card(topic.title, sources)
        if card.get("skip"):
            print("  건너뜀:", card.get("skip_reason"))
            continue

        now = datetime.now(KST)
        out_dir = ROOT / "posts" / now.strftime("%Y%m%d-%H%M")
        presses = [p for p, _ in sources] + [p for p in topic.presses if p not in [s[0] for s in sources]]
        photo = photos.find_photo(card.get("image_query", ""))
        pages = render.build_pages(card, presses, now.strftime("%Y.%m.%d"), photo)
        paths = render.render(pages, out_dir)
        if REELS_ON:
            try:
                from cardnews import reel
                reel.make_reel(paths, REEL)
                reel.check_video(REEL)
                print(f"  릴스 영상 완료: {REEL}")
                if os.environ.get("DRY_RUN", "false").lower() == "true":
                    import shutil
                    shutil.copy(REEL, out_dir / "reel.mp4")  # 시험 실행 때만 미리보기용으로 남김
            except Exception as e:  # noqa: BLE001 - 릴스가 실패해도 카드뉴스는 올림
                print(f"::warning::릴스 영상 만들기 실패: {e}")

        tags = " ".join(card.get("hashtags", [])[:5])
        caption = (
            f"{card['caption']}\n\n"
            f"출처: {', '.join(presses[:5])} 보도 종합 (네이버뉴스 언론사별 많이 본 뉴스 기준)\n"
            "AI가 여러 기사를 바탕으로 요약한 콘텐츠입니다.\n\n"
            f"{tags}"
        )[:2200]
        PENDING.parent.mkdir(exist_ok=True)
        PENDING.write_text(
            json.dumps(
                {
                    "topic": topic.title,
                    "article_ids": [a.article_id for a in topic.articles],
                    "urls": [a.url for a in arts],
                    "images": [str(p.relative_to(ROOT)) for p in paths],
                    "caption": caption,
                    "created": now.isoformat(),
                },
                ensure_ascii=False, indent=1,
            ),
            "utf-8",
        )
        print(f"  완료: 이미지 {len(paths)}장 -> {out_dir}")
        return

    print("\n이번 회차에 올릴 만한 주제가 없어 건너뜁니다.")


def cmd_publish() -> None:
    from cardnews import instagram

    if not PENDING.exists():
        print("게시할 카드가 없습니다.")
        return
    job = json.loads(PENDING.read_text("utf-8"))
    base = os.environ.get("IMAGE_BASE_URL", "").rstrip("/")
    if not base:
        raise SystemExit("IMAGE_BASE_URL 이 없습니다.")
    urls = [f"{base}/{p}" for p in job["images"]]

    if os.environ.get("DRY_RUN", "false").lower() == "true":
        print("[DRY_RUN] 게시하지 않고 끝냅니다. 이미지 주소:", *urls, sep="\n")
        PENDING.unlink()
        return

    history = load_state()
    if not CARDS_ON:  # 릴스로만 게시
        if not REELS_ON:
            print("슬라이드와 릴스가 모두 꺼져 있어 게시하지 않습니다.")
            PENDING.unlink()
            return
        from cardnews import reel
        if not REEL.exists():  # 다른 실행에서 만든 카드면 영상을 다시 만듦
            reel.make_reel([ROOT / p for p in job["images"]], REEL)
        reel.check_video(REEL)
        # 여기서 실패하면 실행이 실패로 표시되어 알 수 있음
        reel_id = instagram.publish_reel(REEL, job["caption"], False)
        history.append({**job, "reel_id": reel_id, "published": datetime.now(KST).isoformat()})
        save_state(history)
        PENDING.unlink()
        print("릴스 게시 완료(격자에는 안 보임), media id:", reel_id)
        return

    media_id = instagram.publish_carousel(urls, job["caption"])
    entry = {**job, "media_id": media_id, "published": datetime.now(KST).isoformat()}
    history.append(entry)
    save_state(history)
    PENDING.unlink()
    print("게시 완료, media id:", media_id)

    if REELS_ON:
        try:
            from cardnews import reel
            if not REEL.exists():  # 다른 실행에서 만든 카드면 영상을 다시 만듦
                reel.make_reel([ROOT / p for p in job["images"]], REEL)
            reel.check_video(REEL)
            to_feed = os.environ.get("REELS_TO_FEED", "false").lower() == "true"
            entry["reel_id"] = instagram.publish_reel(REEL, job["caption"], to_feed)
            save_state(history)
            print("릴스 게시 완료, media id:", entry["reel_id"])
        except Exception as e:  # noqa: BLE001
            print(f"::warning::릴스 게시 실패(카드뉴스는 게시됨): {e}")


def main() -> None:
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "generate":
        cmd_generate()
    elif cmd == "publish":
        cmd_publish()
    elif cmd == "whoami":
        from cardnews import instagram
        print(instagram.whoami())
    elif cmd == "refresh-token":
        from cardnews import instagram
        sys.stdout.write(instagram.refresh_token())
    else:
        print(__doc__)
        sys.exit(1)


if __name__ == "__main__":
    main()
