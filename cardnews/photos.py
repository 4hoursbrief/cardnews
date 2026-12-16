"""무료 스톡 사진으로 카드 배경 가져오기.

- PIXABAY_API_KEY 가 있으면 Pixabay, 없거나 실패하면 PEXELS_API_KEY 로 Pexels 를 시도한다.
- 둘 다 없거나 실패하면 사진 없이 기존 디자인으로 만든다.
- 기사 사진은 저작권 때문에 쓰지 않는다. 주제 분위기에 맞는 일반 스톡 사진만 쓴다.
- 사진은 내려받아 카드 이미지 안에 합성한다(Pixabay 는 원본 URL 을 계속 링크하는 방식 금지).
- 실존 인물·브랜드가 주인공인 사진은 피하도록 검색어를 사물·장소·풍경으로 만든다.
"""
from __future__ import annotations

import base64
import os

import requests


# 사진에 사람이 나오면 기사 속 실존 인물로 오해할 수 있어 건너뜀
PEOPLE_WORDS = (
    "person", "people", "woman", "women", "man", "men", "girl", "boy", "child", "children",
    "kid", "baby", "face", "portrait", "model", "lady", "guy", "human", "selfie", "couple",
    "family", "businessman", "businesswoman", "worker", "student", "crowd", "hand", "hands",
)


def _has_people(text: str) -> bool:
    words = {w.strip(" .,") for w in (text or "").lower().replace(",", " ").split()}
    return any(w in words for w in PEOPLE_WORDS)


def _key(name: str) -> str:
    return (os.environ.get(name) or "").strip()  # 앞뒤 공백·줄바꿈 제거


def _download(url: str) -> str:
    img = requests.get(url, timeout=30)
    img.raise_for_status()
    return "data:image/jpeg;base64," + base64.b64encode(img.content).decode()


def _pixabay(query: str) -> dict | None:
    key = _key("PIXABAY_API_KEY")
    if not key:
        return None
    r = requests.get(
        "https://pixabay.com/api/",
        params={"key": key, "q": query, "image_type": "photo", "orientation": "vertical",
                "safesearch": "true", "per_page": 20},
        timeout=20,
    )
    r.raise_for_status()
    hits = [h for h in r.json().get("hits", []) if not _has_people(h.get("tags", ""))]
    if not hits:
        return None
    h = hits[0]
    return {"data_uri": _download(h["largeImageURL"]), "credit": f"{h.get('user', 'Unknown')} / Pixabay"}


def _pexels(query: str) -> dict | None:
    key = _key("PEXELS_API_KEY")
    if not key:
        return None
    r = requests.get(
        "https://api.pexels.com/v1/search",
        headers={"Authorization": key},
        params={"query": query, "orientation": "portrait", "per_page": 20, "size": "medium"},
        timeout=20,
    )
    r.raise_for_status()
    photos = [p for p in r.json().get("photos", []) if not _has_people(p.get("alt", ""))]
    if not photos:
        return None
    p = photos[0]
    return {"data_uri": _download(p["src"]["large2x"]), "credit": f"{p.get('photographer', 'Unknown')} / Pexels"}


def find_photo(query: str) -> dict | None:
    """검색어로 세로 사진 1장을 찾아 {'data_uri', 'credit'} 를 돌려준다. 실패하면 None."""
    if not query:
        return None
    for name, fn in (("Pixabay", _pixabay), ("Pexels", _pexels)):
        try:
            got = fn(query)
            if got:
                print(f"  배경 사진: {name} ({query})")
                return got
        except Exception as e:  # noqa: BLE001 - 사진은 없어도 카드는 만든다
            msg = str(e).split(" for url")[0]  # 키가 로그에 찍히지 않도록 주소는 빼
            print(f"  {name} 사진 가져오기 실패: {msg}")
    print("  배경 사진 없이 진행")
    return None
