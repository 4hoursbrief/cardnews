"""인스타 토큰 권한 점검 (댓글 내용·작성자는 출력하지 않음)."""
import json, os, sys
from pathlib import Path
import requests
tok, user = os.environ["IG_ACCESS_TOKEN"], os.environ["IG_USER_ID"]
host = "graph.instagram.com" if tok.startswith("IG") else "graph.facebook.com"
B = f"https://{host}/v25.0"
print("토큰 종류:", "Instagram 로그인" if tok.startswith("IG") else "Facebook/비즈니스 포트폴리오")
def get(path, **p):
    r = requests.get(f"{B}/{path}", params={**p, "access_token": tok}, timeout=30)
    try: d = r.json()
    except ValueError: d = {}
    return r.status_code, d
s, d = get("me/permissions")
if s == 200:
    print("권한:", ", ".join(f"{x['permission']}={x['status']}" for x in d.get("data", [])))
else:
    print("권한 목록 조회 불가:", s, d.get("error", {}).get("message", "")[:120])
s, d = get(user, fields="username")
print("계정 조회:", "성공" if s == 200 else f"실패 {s}")
media = json.loads(Path("state/reels.json").read_text("utf-8"))[-1]["media_id"]
s, d = get(f"{media}/comments", fields="id,timestamp", limit=50)
print("댓글 읽기:", f"성공, 최근 릴스 댓글 {len(d.get('data', []))}개" if s == 200 else f"실패 {s}: {d.get('error', {}).get('message', '')[:150]}")
s, d = get(f"{user}", fields="id,username,followers_count")
s2, d2 = get("me/accounts", fields="id,name")
print("연결된 페이지:", f"{len(d2.get('data', []))}개" if s2 == 200 else f"조회 불가 {s2}")
