"""Instagram API (Instagram 로그인 방식)로 캐러셀 게시."""
from __future__ import annotations

import os
import time

import requests

API_VER = os.environ.get("IG_API_VERSION", "v25.0")


def _base() -> str:
    # Instagram 로그인 토큰(IG...)은 graph.instagram.com,
    # 비즈니스 포트폴리오/Facebook 로그인 토큰(EAA...)은 graph.facebook.com
    host = "graph.instagram.com" if _token().startswith("IG") else "graph.facebook.com"
    return f"https://{host}/{API_VER}"


def _token() -> str:
    return os.environ["IG_ACCESS_TOKEN"]


def _check(r: requests.Response) -> dict:
    try:
        data = r.json()
    except ValueError:
        r.raise_for_status()
        raise
    if r.status_code >= 400 or "error" in data:
        err = data.get("error", {})
        # 토큰이 로그에 찍히지 않도록 메시지만 남김
        raise RuntimeError(f"Instagram API 오류 {r.status_code}: {err.get('message', data)}")
    return data


def _post(path: str, params: dict) -> dict:
    params = {**params, "access_token": _token()}
    return _check(requests.post(f"{_base()}/{path}", data=params, timeout=60))


def _get(path: str, params: dict) -> dict:
    params = {**params, "access_token": _token()}
    return _check(requests.get(f"{_base()}/{path}", params=params, timeout=60))


def _wait_ready(container_id: str, tries: int = 20) -> None:
    for _ in range(tries):
        st = _get(container_id, {"fields": "status_code"}).get("status_code")
        if st == "FINISHED":
            return
        if st in ("ERROR", "EXPIRED"):
            raise RuntimeError(f"컨테이너 {container_id} 처리 실패: {st}")
        time.sleep(5)
    raise RuntimeError(f"컨테이너 {container_id} 처리 시간 초과")


def publish_carousel(image_urls: list[str], caption: str) -> str:
    if not 2 <= len(image_urls) <= 10:
        raise ValueError("캐러셀은 이미지 2~10장이어야 합니다.")
    user = os.environ["IG_USER_ID"]

    children = []
    for url in image_urls:
        c = _post(f"{user}/media", {"image_url": url, "is_carousel_item": "true"})
        children.append(c["id"])
    for cid in children:
        _wait_ready(cid)

    params = {"media_type": "CAROUSEL", "children": ",".join(children), "caption": caption}
    if os.environ.get("IG_AI_LABEL", "true").lower() == "true":
        try:
            carousel = _post(f"{user}/media", {**params, "is_ai_generated": "true"})
        except RuntimeError as e:
            print(f"AI 표시 옵션이 거부되어 빼고 다시 시도합니다: {e}")
            carousel = _post(f"{user}/media", params)
    else:
        carousel = _post(f"{user}/media", params)

    _wait_ready(carousel["id"])
    res = _post(f"{user}/media_publish", {"creation_id": carousel["id"]})
    return res["id"]


def publish_reel(video_path, caption: str, share_to_feed: bool = False, thumb_ms: int | None = None) -> str:
    """릴스 게시: 영상 파일을 인스타 서버로 직접 올림(공개 주소 필요 없음)."""
    user = os.environ["IG_USER_ID"]
    params = {"media_type": "REELS", "upload_type": "resumable", "caption": caption,
              "share_to_feed": "true" if share_to_feed else "false"}
    if thumb_ms:  # 대표사진으로 쓸 장면 위치
        params["thumb_offset"] = str(thumb_ms)
    if os.environ.get("IG_AI_LABEL", "true").lower() == "true":
        try:
            c = _post(f"{user}/media", {**params, "is_ai_generated": "true"})
        except RuntimeError as e:
            print(f"AI 표시 옵션이 거부되어 빼고 다시 시도합니다: {e}")
            c = _post(f"{user}/media", params)
    else:
        c = _post(f"{user}/media", params)
    data = open(video_path, "rb").read()
    up = requests.post(
        f"https://rupload.facebook.com/ig-api-upload/{API_VER}/{c['id']}",
        data=data, timeout=300,
        headers={"Authorization": f"OAuth {_token()}", "offset": "0", "file_size": str(len(data))},
    )
    _check(up)
    _wait_ready(c["id"], tries=72)  # 영상 처리는 몇 분 걸릴 수 있음
    return _post(f"{user}/media_publish", {"creation_id": c["id"]})["id"]


def whoami() -> dict:
    if _token().startswith("IG"):
        return _get("me", {"fields": "user_id,username,account_type"})
    return _get(os.environ["IG_USER_ID"], {"fields": "id,username"})


def refresh_token() -> str:
    if not _token().startswith("IG"):
        return ""  # 시스템 사용자 토큰은 만료되지 않아 갱신 불필요
    r = requests.get(
        "https://graph.instagram.com/refresh_access_token",
        params={"grant_type": "ig_refresh_token", "access_token": _token()},
        timeout=60,
    )
    return _check(r)["access_token"]
