"""Pexels 무료 사진으로 카드 배경 가져오기 (PEXELS_API_KEY 가 있을 때만).

- 기사 사진은 저작권 때문에 쓰지 않는다. 대신 주제와 어울리는 일반 스톡 사진을 쓴다.
- Pexels 라이선스: 상업적 이용 가능, 출처 표기는 권장 사항(출처 슬라이드에 표기함).
- 실존 인물 사진처럼 보이지 않도록 사람 얼굴이 주인공인 사진은 피하는 검색어를 쓴다.
"""
from __future__ import annotations

import base64
import os

import requests

API = "https://api.pexels.com/v1/search"


def find_photo(query: str) -> dict | None:
    """검색어로 세로 사진 1장을 찾아 {'data_uri', 'credit'} 를 돌려준다. 실패하면 None."""
    key = (os.environ.get("PEXELS_API_KEY") or "").strip()  # 앞뒤 공백·줄바꿈 제거
    if not key or not query:
        return None
    try:
        r = requests.get(
            API,
            headers={"Authorization": key},
            params={"query": query, "orientation": "portrait", "per_page": 5, "size": "medium"},
            timeout=20,
        )
        r.raise_for_status()
        photos = r.json().get("photos", [])
        if not photos:
            return None
        p = photos[0]
        img = requests.get(p["src"]["large2x"], timeout=30)
        img.raise_for_status()
        b64 = base64.b64encode(img.content).decode()
        return {
            "data_uri": f"data:image/jpeg;base64,{b64}",
            "credit": f"{p.get('photographer', 'Unknown')} / Pexels",
        }
    except Exception as e:  # noqa: BLE001 - 사진은 없어도 카드는 만든다
        print("  배경 사진 가져오기 실패, 사진 없이 진행:", e)
        return None
