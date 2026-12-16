"""Claude API로 카드뉴스 문구 작성 + 원문 베끼기 검사."""
from __future__ import annotations

import json
import os
import re
import subprocess
from difflib import SequenceMatcher

import requests

API_URL = "https://api.anthropic.com/v1/messages"
MODEL = os.environ.get("CLAUDE_MODEL", "claude-sonnet-5-5")
COPY_LIMIT = 20  # 원문과 이 글자 수 이상 똑같이 이어지면 다시 쓰게 함

SYSTEM = """너는 인스타그램 카드뉴스 편집자다. 여러 언론사 기사를 참고해 한 주제를 짧게 정리한다.

반드시 지킬 것:
- 기사 문장을 옮기지 말고 사실만 뽑아 완전히 새로운 문장으로 쓴다. 직접 인용(따옴표 발언) 금지.
- 기사에 없는 내용, 추측, 의견, 과장, 낚시성 표현 금지. 정치·사회 이슈는 중립적으로 쓴다.
- 기사끼리 내용이 다르면 확실히 일치하는 사실만 쓴다.
- 날짜·월·요일은 기사에 정확히 적힌 경우에만 쓴다. 추측해서 쓰지 말고, 애매하면 '이번', '지난' 같은 표현도 빼고 날짜 없이 쓴다.
- 다음 경우는 skip=true 로 하고 아무것도 쓰지 않는다:
  정치 기사(정당·정치인·국회·선거·탄핵·장관 임명·정치인 관련 수사와 재판·여야 공방 등),
  자살·자해, 성범죄, 미성년자가 피해자인 사건, 일반인(공인 아님)의 사망·사고·범죄,
  확인되지 않은 의혹·루머만으로 된 기사, 광고성 기사, 내용이 너무 부족한 경우.

출력은 JSON 한 개만, 다른 말 없이:
{
  "skip": false,
  "skip_reason": "",
  "category": "경제 / 생활 / IT / 연예 / 스포츠 / 사회 / 국제 / 정치 중 하나",
  "image_query": "배경 사진 검색어. 영어 2~4단어, 사람이 나오지 않는 사물·장소·풍경 (예: stock market chart, rainy city street, gift box). 사람·얼굴·인물 단어, 로고·브랜드 금지",
  "cover_title": "표지 제목, 20자 이내",
  "cover_sub": "표지 부제, 30자 이내",
  "slides": [ {"heading": "18자 이내", "body": "90자 이내, 2~3문장"} ],
  "caption": "인스타 본문 300자 이내. 핵심 요약 2~3문장",
  "hashtags": ["#태그", "..."]
}
slides 는 3~5장. hashtags 는 5개 이내."""


def _call(messages: list[dict]) -> str:
    # Pro/Max 구독 토큰이 있으면 Claude Code CLI(구독 사용량)로, 없으면 API 키로
    if os.environ.get("CLAUDE_CODE_OAUTH_TOKEN"):
        return _call_cli(messages)
    return _call_api(messages)


def _call_cli(messages: list[dict]) -> str:
    convo = "\n\n".join(
        ("[이전 너의 답]\n" if m["role"] == "assistant" else "") + m["content"] for m in messages
    )
    prompt = f"{SYSTEM}\n\n---\n\n{convo}"
    cmd = ["claude", "-p", "--output-format", "text"]
    if os.environ.get("CLAUDE_CLI_MODEL"):
        cmd += ["--model", os.environ["CLAUDE_CLI_MODEL"]]
    env = {k: v for k, v in os.environ.items() if k != "ANTHROPIC_API_KEY"}  # 구독 토큰만 쓰도록
    r = subprocess.run(cmd, input=prompt, capture_output=True, text=True, timeout=300, env=env)
    if r.returncode != 0:
        raise RuntimeError(f"claude CLI 실패: {r.stderr.strip()[:500]}")
    return r.stdout


def _call_api(messages: list[dict]) -> str:
    r = requests.post(
        API_URL,
        headers={
            "x-api-key": os.environ["ANTHROPIC_API_KEY"],
            "anthropic-version": "2023-06-01",
            "content-type": "application/json",
        },
        json={"model": MODEL, "max_tokens": 2000, "system": SYSTEM, "messages": messages},
        timeout=120,
    )
    r.raise_for_status()
    return "".join(b.get("text", "") for b in r.json()["content"])


def _parse(text: str) -> dict:
    m = re.search(r"\{.*\}", text, re.S)
    if not m:
        raise ValueError("모델 응답에서 JSON을 찾지 못함")
    return json.loads(m.group(0))


def longest_copy(generated: str, sources: list[str]) -> int:
    g = re.sub(r"\s+", "", generated)
    best = 0
    for src in sources:
        s = re.sub(r"\s+", "", src)
        sm = SequenceMatcher(None, g, s, autojunk=False)
        best = max(best, sm.find_longest_match(0, len(g), 0, len(s)).size)
    return best


def _all_text(card: dict) -> str:
    parts = [card.get("cover_title", ""), card.get("cover_sub", ""), card.get("caption", "")]
    for s in card.get("slides", []):
        parts += [s.get("heading", ""), s.get("body", "")]
    return " ".join(parts)


def write_card(topic_title: str, sources: list[tuple[str, str]]) -> dict:
    """sources: [(언론사, 본문)] -> 카드 dict. 문제 있으면 {'skip': True, ...}."""
    src_block = "\n\n".join(f"[{press}]\n{text}" for press, text in sources)
    from datetime import datetime, timedelta, timezone
    today = datetime.now(timezone(timedelta(hours=9))).strftime("%Y년 %m월 %d일")
    messages = [{"role": "user", "content": f"오늘 날짜(한국): {today}\n주제: {topic_title}\n\n참고 기사:\n{src_block}"}]
    texts = [t for _, t in sources]

    for attempt in range(2):
        raw = _call(messages)
        card = _parse(raw)
        if card.get("skip"):
            return card
        if "정치" in str(card.get("category", "")):
            return {"skip": True, "skip_reason": "정치 주제라 건너뜀"}
        n = longest_copy(_all_text(card), texts)
        if n < COPY_LIMIT:
            if not 3 <= len(card.get("slides", [])) <= 5:
                card["slides"] = card.get("slides", [])[:5]
            return card
        messages += [
            {"role": "assistant", "content": raw},
            {
                "role": "user",
                "content": f"원문과 {n}글자가 똑같이 이어지는 부분이 있다. "
                "모든 문장을 완전히 새 표현으로 다시 써서 같은 형식의 JSON으로 다시 출력해.",
            },
        ]
    return {"skip": True, "skip_reason": "원문과 너무 비슷한 문장이 계속 나와서 건너뜀"}
