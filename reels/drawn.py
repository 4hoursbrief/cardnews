"""코드로 그린 릴스 (B 3D, C 손그림, E 8비트). 마지막 장면에 상품 대표사진 1장.

화면: <테마>_<b|c|e>.html (지금은 거품기만). 그림이 없는 테마는 기존 방식 그대로 만듭니다.
"""
from __future__ import annotations

import base64
import json
import subprocess
import wave
from pathlib import Path

import numpy as np
import requests

HERE = Path(__file__).parent
STYLES = {"frother": ["b", "c", "e"]}  # 그 테마를 올릴 때마다 B -> C -> E 순서
PHOTO_ON = True  # False 로 바꾸면 사진 없이 만듭니다
R, TOTAL = 44100, 10.0
N = int(R * TOTAL)


def style_for(key: str, history: list[dict]) -> str | None:
    order = STYLES.get(key)
    if not order:
        return None
    done = sum(1 for h in history if h.get("theme") == key and h.get("style"))
    return order[done % len(order)]


def fetch_photo(url: str) -> str | None:
    """쿠팡 검색 API 가 준 상품 대표사진을 data URI 로. 실패하면 None (사진 없이 만듦)."""
    from urllib.parse import urlparse

    if not PHOTO_ON:
        return None
    u = urlparse(url or "")
    if u.scheme != "https" or not (u.hostname or "").endswith((".coupang.com", ".coupangcdn.com")):
        print("::warning::대표사진 주소가 없거나 쿠팡 주소가 아닙니다:", u.hostname)
        return None
    try:
        r = requests.get(url, timeout=20)
    except requests.RequestException as e:
        print("::warning::대표사진을 받지 못했습니다:", type(e).__name__)
        return None
    data = r.content
    kinds = ((b"\xff\xd8\xff", "image/jpeg"), (b"\x89PNG", "image/png"), (b"RIFF", "image/webp"), (b"GIF8", "image/gif"))
    mime = next((m for sig, m in kinds if data.startswith(sig)), None)
    if r.status_code != 200 or not mime or len(data) > 8_000_000:
        print("::warning::대표사진 형식이 이상해 넣지 않습니다. 상태", r.status_code)
        return None
    return f"data:{mime};base64," + base64.b64encode(data).decode()


# ---------- 소리 (직접 합성) ----------
def sound(style: str, path: Path) -> None:
    rng = np.random.default_rng(5)
    m = np.zeros(N)
    hz = lambda k: 440 * 2 ** ((k - 69) / 12)

    def add(t, x, g):
        i = max(0, int(t * R))
        x = x[:max(0, N - i)]
        m[i:i + len(x)] += x * g

    def tt(d):
        return np.arange(int(R * d)) / R

    def tone(f, d, dec, h=(1, .25), a=.004):
        t = tt(d)
        return sum(c * np.sin(2 * np.pi * f * (k + 1) * t) for k, c in enumerate(h)) * np.exp(-t * dec) * np.minimum(1, t / a)

    def square(f, d, dec=4, duty=.5):
        t = tt(d)
        return np.where((f * t) % 1 < duty, 1., -1.) * np.exp(-t * dec) * np.minimum(1, (d - t) / .01)

    def sweep(f0, f1, d, dec):
        t = tt(d)
        f = f0 + (f1 - f0) * t / d
        return np.sin(2 * np.pi * np.cumsum(f) / R) * np.exp(-t * dec) * np.minimum(1, t / .002)

    def noise(d, lo, env):
        k = int(R * d)
        x = rng.standard_normal(k + lo + 1)
        x = np.convolve(x, np.ones(lo) / lo, "valid")[:k + 1]
        x = x[1:] - (x[:-1] if lo <= 3 else 0)
        return x / np.abs(x).max() * env(np.linspace(0, 1, k))

    hann = lambda u: np.sin(np.pi * u) ** 2
    decay = lambda a: (lambda u: np.exp(-u * a))
    pop = lambda f: sweep(f, f * 1.8, .07, 35)

    def whoosh(t, g=.45):
        add(t - .2, noise(.45, 14, hann), g)

    def ding(t, notes, g=.16, step=.07):
        for j, k in enumerate(notes):
            add(t + j * step, tone(hz(k), 1.1, 4), g)

    if style == "b":
        for bar, ch in enumerate([(48, 60, 64, 67), (45, 60, 64, 69), (41, 60, 65, 69), (43, 62, 67, 71)]):
            d = 2.8
            t = tt(d)
            e = np.minimum(1, t / .6) * np.minimum(1, (d - t) / .6)
            add(bar * 2.5 - .1, sum(np.sin(2 * np.pi * hz(k) * t + k) for k in ch) * e, .045)
            for j in range(5):
                add(bar * 2.5 + j * .5, tone(hz(ch[1 + j % 3] + 12), .9, 5), .05)
        whoosh(.35)
        whoosh(2.4, .3)
        add(2.72, sweep(500, 140, .18, 18), .5)  # 퐁당
        t = tt(2.8)
        ph = np.cumsum(190 + 25 * np.sin(2 * np.pi * 3 * t)) / R
        motor = (np.sin(2 * np.pi * ph) + .5 * np.sin(4 * np.pi * ph) + .3 * np.sin(6 * np.pi * ph)) * (1 + .3 * np.sin(2 * np.pi * 31 * t)) \
            + noise(2.8, 5, lambda u: np.ones_like(u)) * .5
        add(2.8, motor * np.minimum(1, t / .25) * np.minimum(1, (2.8 - t) / .3), .1)
        for _ in range(150):
            u = rng.random()
            add(2.9 + u * 3.2, pop(rng.uniform(500, 1900)), .05 + .1 * rng.random())
        whoosh(5.7)
        add(6.0, noise(.9, 8, hann), .12)
        ding(6.5, (84, 88, 91))
        ding(7.8, (72, 76, 79, 84))
        add(7.8, sweep(130, 45, .22, 16), .5)
    elif style == "c":
        def scratch(t, d, g=.14):
            x = noise(d, 3, lambda u: np.minimum(1, u * 12) * np.minimum(1, (1 - u) * 12))
            x *= .55 + .45 * np.sin(2 * np.pi * 17 * tt(d)[:len(x)])
            add(t, x, g)

        mel = [72, 76, 79, 76, 74, 77, 81, 77, 76, 79, 84, 79, 77, 74, 72, 79, 72, 76, 79, 84]
        for i, k in enumerate(mel):
            add(i * .5, tone(hz(k), .5, 9, (1, 0, .35)), .16)
            add(i * .5, tone(hz(k - 24), .5, 7), .1 if i % 2 == 0 else 0)
        for i in range(5):
            scratch(.3 + i * .2, .18)
            add(.45 + i * .2, pop(500 + 80 * i), .2)
        scratch(1.5, .55, .24)
        add(1.95, pop(330), .4)
        for t_, d in ((2.6, .7), (3.2, .5), (5.25, .7), (5.7, .55), (7.6, .9), (8.0, .7), (8.35, .5)):
            scratch(t_, d)
        for t_ in (2.5, 5.2, 7.4):
            whoosh(t_ + .05, .3)
        t = tt(1.4)
        add(3.6, np.sin(2 * np.pi * 210 * t) * (1 + .6 * np.sin(2 * np.pi * 26 * t)) * np.minimum(1, t / .1) * np.minimum(1, (1.4 - t) / .2), .07)
        for i in range(34):
            add(3.45 + i * .045, pop(rng.uniform(600, 1500)), .09)
        ding(6.25, (84, 88, 91), .13, .18)
        ding(7.75, (76, 79, 84), .14)
    else:
        seq = [72, 0, 76, 0, 79, 76, 72, 0, 74, 0, 77, 0, 81, 77, 74, 0]
        for i in range(80):
            t_ = i * .125
            if t_ >= 8.6:
                break
            k = seq[i % 16]
            if k and not 2.5 <= t_ < 3.5:
                add(t_, square(hz(k), .11, 10, .25), .075)
            if i % 4 == 0:
                add(t_, square(hz([48, 43, 45, 41][i // 16 % 4]), .22, 5), .09)
            if i % 4 == 2:
                add(t_, noise(.04, 2, decay(7)), .07)
        for i in range(9):
            add(1.35 + i * .07, np.concatenate([square(hz(83), .05, 1), square(hz(88), .12, 14)]), .09)
        for i, k in enumerate((60, 64, 67, 72, 76, 79, 84)):
            add(2.9 + i * .07, square(hz(k), .1, 3), .12)
        add(3.45, square(hz(88), .5, 5), .1)
        for i in range(14):
            add(3.25 + i * .05, square(1200, .02, 20), .07)
        t = tt(2.2)
        add(4.6, np.where((np.cumsum(90 + 60 * np.sin(2 * np.pi * 14 * t)) / R) % 1 < .5, 1., -1.) * np.minimum(1, (2.2 - t) / .2), .045)
        for i in range(45):
            u = i / 45
            add(4.8 + u * 1.9, sweep(300 + 900 * u, 600 + 1500 * u, .05, 20), .12)
        for i, k in enumerate((72, 76, 79, 84)):
            add(6.7 + i * .06, square(hz(k), .15, 4), .13)
        for t_, k, d in ((7.2, 72, .12), (7.32, 72, .12), (7.44, 72, .12), (7.58, 79, .28), (7.9, 76, .12), (8.05, 84, .7)):
            add(t_, square(hz(k), d, 2), .14)
        for t_ in (2.5, 4.5, 7.2):
            add(t_ - .12, noise(.24, 2, hann), .2)

    m *= np.minimum(1, (TOTAL - np.arange(N) / R) / .4)
    x = np.tanh(m * 1.3)
    x *= .82 / np.abs(x).max()
    with wave.open(str(path), "wb") as w:
        w.setparams((1, 2, R, 0, "NONE", ""))
        w.writeframes((x * 32767).astype("<i2").tobytes())


# ---------- 영상 ----------
def open_page(browser, key: str, style: str, name: str, photo: str | None):
    """화면을 열고 (page, t초의 JPEG 를 돌려주는 함수)를 반환."""
    pg = browser.new_page(viewport={"width": 1080, "height": 1920})
    errors: list[str] = []
    pg.on("pageerror", lambda e: errors.append(str(e)))
    pg.add_init_script(f"window.NAME={json.dumps(name, ensure_ascii=False)};window.PHOTO={json.dumps(photo)}")
    pg.goto((HERE / f"{key}_{style}.html").as_uri())
    pg.evaluate("document.fonts.ready")
    pg.evaluate("window.ready")
    if errors:
        raise RuntimeError(errors[0][:200])
    canvas = pg.evaluate("typeof window.draw==='function'")

    def shot(t: float) -> bytes:
        if canvas:
            return base64.b64decode(pg.evaluate(f"window.draw({t})").split(",", 1)[1])
        pg.evaluate(f"window.seek({t})")
        return pg.screenshot(type="jpeg", quality=92)

    return pg, shot


def usable(browser, photo: str | None) -> str | None:
    """브라우저가 못 여는 사진이나 너무 작은 사진은 뺍니다."""
    if not photo:
        return None
    pg = browser.new_page()
    ok = pg.evaluate("async s=>{const i=new Image();i.src=s;try{await i.decode();return i.naturalWidth>=100}catch(e){return false}}", photo)
    pg.close()
    if not ok:
        print("::warning::대표사진을 열 수 없어 넣지 않습니다.")
    return photo if ok else None


def render(key: str, style: str, name: str, photo: str | None, path: Path) -> None:
    from playwright.sync_api import sync_playwright

    path.parent.mkdir(exist_ok=True)
    wav, tmp = path.parent / "s.wav", path.parent / "v.tmp.mp4"
    sound(style, wav)
    ff = subprocess.Popen(
        ["ffmpeg", "-y", "-loglevel", "error", "-f", "image2pipe", "-c:v", "mjpeg", "-framerate", "30", "-i", "-", "-i", str(wav),
         "-vf", "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p", "-c:v", "libx264", "-crf", "19", "-preset", "veryfast",
         "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv",
         "-c:a", "aac", "-b:a", "128k", "-ar", "44100", "-shortest", "-movflags", "+faststart", str(tmp)], stdin=subprocess.PIPE)
    try:
        with sync_playwright() as p:
            b = p.chromium.launch()
            _, shot = open_page(b, key, style, name, usable(b, photo))
            for f in range(int(TOTAL * 30)):
                ff.stdin.write(shot(f / 30))
            b.close()
    except BaseException:
        ff.kill()
        raise
    ff.stdin.close()
    if ff.wait():
        raise RuntimeError("ffmpeg 실패")
    tmp.rename(path)
