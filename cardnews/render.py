"""카드 이미지 만들기: HTML 템플릿 -> Playwright 캡처 (1080x1350 JPEG)."""
from __future__ import annotations

import html
import os
from pathlib import Path

from playwright.sync_api import sync_playwright

W, H = 1080, 1350
BRAND = os.environ.get("BRAND_NAME", "오늘의 뉴스 카드")

CSS = """
* { margin:0; padding:0; box-sizing:border-box; }
html,body { width:%(W)dpx; height:%(H)dpx; }
body { font-family:'Noto Sans KR','Noto Sans CJK KR','Apple SD Gothic Neo',sans-serif;
       word-break:keep-all; overflow-wrap:break-word; }
.card { width:100%%; height:100%%; position:relative; padding:110px 96px; display:flex; flex-direction:column; }
.brand { font-size:30px; font-weight:700; letter-spacing:-0.5px; opacity:.85; }
.foot { position:absolute; left:96px; right:96px; bottom:80px; display:flex; justify-content:space-between;
        font-size:26px; opacity:.6; }

.cover { background:#10162f; color:#fff; }
.cover .tag { display:inline-block; background:#ffcf33; color:#10162f; font-weight:800; font-size:30px;
              padding:10px 22px; border-radius:8px; margin-top:auto; align-self:flex-start; }
.cover h1 { font-size:96px; line-height:1.22; font-weight:900; letter-spacing:-3px; margin-top:36px; }
.cover p { font-size:42px; line-height:1.45; margin-top:36px; color:#c9cff0; font-weight:500; margin-bottom:170px; }

.page { background:#f6f4ef; color:#151515; }
.page .num { font-size:150px; font-weight:900; color:#ffcf33; line-height:1; margin-top:80px;
             -webkit-text-stroke:3px #10162f; }
.page h2 { font-size:72px; line-height:1.25; font-weight:900; letter-spacing:-2px; margin-top:40px; color:#10162f; }
.page .bar { width:120px; height:10px; background:#10162f; margin:52px 0 48px; }
.page p { font-size:48px; line-height:1.6; font-weight:500; letter-spacing:-1px; }

.src { background:#10162f; color:#fff; }
.src h2 { font-size:60px; font-weight:900; margin-top:110px; }
.src ul { list-style:none; margin-top:48px; font-size:40px; line-height:1.7; color:#c9cff0; }
.src .note { margin-top:auto; margin-bottom:150px; font-size:32px; line-height:1.6; color:#9aa3cf; }
""" % {"W": W, "H": H}


def _e(s: str) -> str:
    return html.escape(s or "").replace("\n", "<br>")


def _wrap(body: str, cls: str, page_no: str, date: str) -> str:
    return f"""<!doctype html><html><head><meta charset="utf-8"><style>{CSS}</style></head>
<body><div class="card {cls}"><div class="brand">{_e(BRAND)}</div>{body}
<div class="foot"><span>{_e(date)}</span><span>{page_no}</span></div></div></body></html>"""


def build_pages(card: dict, presses: list[str], date: str) -> list[str]:
    slides = card["slides"]
    total = len(slides) + 2
    pages = [
        _wrap(
            f'<span class="tag">지금 많이 읽는 뉴스</span>'
            f'<h1>{_e(card["cover_title"])}</h1><p>{_e(card["cover_sub"])}</p>',
            "cover", f"1/{total}", date,
        )
    ]
    for i, s in enumerate(slides, start=1):
        pages.append(
            _wrap(
                f'<div class="num">{i:02d}</div><h2>{_e(s["heading"])}</h2>'
                f'<div class="bar"></div><p>{_e(s["body"])}</p>',
                "page", f"{i + 1}/{total}", date,
            )
        )
    items = "".join(f"<li>· {_e(p)}</li>" for p in presses[:8])
    pages.append(
        _wrap(
            f"<h2>참고한 보도</h2><ul>{items}</ul>"
            '<div class="note">네이버뉴스 언론사별 많이 본 뉴스를 바탕으로<br>'
            "여러 보도의 사실을 AI가 새로 정리했습니다.<br>자세한 내용은 각 언론사 원문을 확인하세요.</div>",
            "src", f"{total}/{total}", date,
        )
    )
    return pages


def render(pages: list[str], out_dir: Path) -> list[Path]:
    out_dir.mkdir(parents=True, exist_ok=True)
    paths = []
    launch = {}
    if os.environ.get("CHROME_PATH"):
        launch["executable_path"] = os.environ["CHROME_PATH"]
    with sync_playwright() as p:
        browser = p.chromium.launch(**launch)
        page = browser.new_page(viewport={"width": W, "height": H}, device_scale_factor=1)
        for i, doc in enumerate(pages, start=1):
            page.set_content(doc, wait_until="load")
            page.wait_for_timeout(150)
            path = out_dir / f"{i:02d}.jpg"
            page.screenshot(path=str(path), type="jpeg", quality=92, full_page=False)
            paths.append(path)
        browser.close()
    return paths
