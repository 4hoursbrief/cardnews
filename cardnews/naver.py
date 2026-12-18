"""네이버 뉴스 '언론사별 많이 본 뉴스' 수집 + 주제 묶기."""
from __future__ import annotations

import re
import time
from dataclasses import dataclass, field

import requests
from bs4 import BeautifulSoup

RANKING_URL = "https://news.naver.com/main/ranking/popularDay.naver"
HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/131.0 Safari/537.36"
    ),
    "Accept-Language": "ko-KR,ko;q=0.9",
}
ARTICLE_ID_RE = re.compile(r"/article/(?:\w+/)?(\d{3})/(\d{10})")


@dataclass
class RankedArticle:
    press: str
    rank: int
    title: str
    url: str
    article_id: str  # "언론사코드/기사번호"


@dataclass
class Topic:
    articles: list[RankedArticle] = field(default_factory=list)
    score: float = 0.0

    @property
    def title(self) -> str:
        return min(self.articles, key=lambda a: a.rank).title

    @property
    def presses(self) -> list[str]:
        return sorted({a.press for a in self.articles})


def _get(url: str, tries: int = 4) -> str:
    # 네이버가 가끔 늦게 응답하므로 기다리는 시간을 늘려가며 다시 시도
    for i in range(tries):
        try:
            r = requests.get(url, headers=HEADERS, timeout=30)
            r.raise_for_status()
            return r.text
        except requests.RequestException as e:
            if i == tries - 1:
                raise
            wait = 15 * (i + 1)
            print(f"  네이버 응답 없음, {wait}초 뒤 다시 시도 ({i + 1}/{tries - 1}): {type(e).__name__}")
            time.sleep(wait)
    raise RuntimeError("unreachable")


def parse_ranking(html: str) -> list[RankedArticle]:
    """랭킹 페이지 HTML에서 언론사별 1~5위 기사 목록을 뽑는다."""
    soup = BeautifulSoup(html, "html.parser")
    out: list[RankedArticle] = []
    boxes = soup.select("div.rankingnews_box")
    for box in boxes:
        name_el = box.select_one(".rankingnews_name")
        press = name_el.get_text(strip=True) if name_el else "언론사 미상"
        links = box.select("ul.rankingnews_list li a.list_title") or box.select(
            "ul.rankingnews_list li a"
        )
        rank = 0
        seen = set()
        for a in links:
            href = a.get("href", "")
            m = ARTICLE_ID_RE.search(href)
            title = a.get_text(" ", strip=True)
            if not m or not title or m.group(0) in seen:
                continue
            seen.add(m.group(0))
            rank += 1
            out.append(
                RankedArticle(
                    press=press,
                    rank=rank,
                    title=title,
                    url=f"https://n.news.naver.com/article/{m.group(1)}/{m.group(2)}",
                    article_id=f"{m.group(1)}/{m.group(2)}",
                )
            )
    if not out:
        raise RuntimeError(
            "랭킹 페이지에서 기사를 찾지 못했습니다. 네이버 화면 구조가 바뀌었을 수 있어요 "
            "(cardnews/naver.py 의 parse_ranking 선택자 확인 필요)."
        )
    return out


def fetch_ranking() -> list[RankedArticle]:
    return parse_ranking(_get(RANKING_URL))


# ---------- 주제 묶기 ----------

def _norm(title: str) -> str:
    t = re.sub(r"\[[^\]]*\]|\([^)]*\)|<[^>]*>", " ", title)  # [단독] (종합) 등 제거
    t = re.sub(r"[^0-9A-Za-z가-힣]", "", t)
    return t


def _bigrams(s: str) -> set[str]:
    return {s[i : i + 2] for i in range(len(s) - 1)} or {s}


def similarity(a: str, b: str) -> float:
    A, B = _bigrams(_norm(a)), _bigrams(_norm(b))
    return len(A & B) / max(1, len(A | B))


def group_topics(articles: list[RankedArticle], threshold: float = 0.28) -> list[Topic]:
    """비슷한 제목끼리 묶고 점수를 매긴다.

    점수 = 각 기사 (6 - 순위) 합 + 서로 다른 언론사 수 x 3
    여러 언론사에서 동시에 많이 읽힌 주제일수록 높다.
    """
    topics: list[Topic] = []
    for art in sorted(articles, key=lambda a: a.rank):
        best, best_sim = None, 0.0
        for t in topics:
            s = max(similarity(art.title, x.title) for x in t.articles)
            if s > best_sim:
                best, best_sim = t, s
        if best and best_sim >= threshold:
            best.articles.append(art)
        else:
            topics.append(Topic(articles=[art]))
    for t in topics:
        t.score = sum(6 - a.rank for a in t.articles) + 3 * len(t.presses)
    return sorted(topics, key=lambda t: t.score, reverse=True)


# ---------- 기사 본문 ----------

def fetch_article_text(url: str, max_chars: int = 4000) -> str:
    """요약용 입력으로만 쓰는 본문 텍스트. 결과물에 그대로 싣지 않는다."""
    soup = BeautifulSoup(_get(url), "html.parser")
    body = soup.select_one("#dic_area") or soup.select_one("#newsct_article")
    if not body:
        return ""
    for tag in body.select("script, style, em.img_desc, .end_photo_org, table"):
        tag.decompose()
    text = re.sub(r"\s+", " ", body.get_text(" ", strip=True))
    time.sleep(0.5)  # 서버 부담 줄이기
    return text[:max_chars]
