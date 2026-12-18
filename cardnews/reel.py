"""카드 이미지들을 15초 안팎의 세로 릴스 영상(1080x1920, 30fps)으로 만든다.

- 배경: 표지 카드를 흐리고 어둡게 깐다(한 번만 계산).
- 카드: 화면 가운데에서 천천히 확대되고, 장이 바뀔 때 0.3초 겹쳐 사라진다.
- 위·아래 글자(브랜드, 저장 유도 문구)는 HTML로 한 번만 그려 덮는다.
- 소리: 저작권 문제 없도록 직접 합성한 잔잔한 화음 + 장 넘김 효과음.
"""
from __future__ import annotations

import html
import math
import os
import subprocess
import tempfile
import wave
from pathlib import Path

import cv2
import numpy as np

W, H, FPS = 1080, 1920, 30
TOTAL = float(os.environ.get("REEL_SECONDS", "15"))
FADE = 0.3
HANDLE = os.environ.get("REEL_HANDLE", "@4hours.brief")
BRAND = os.environ.get("BRAND_NAME", "오늘의 뉴스 카드")


def _durations(n: int) -> list[float]:
    if n <= 2:
        return [TOTAL / max(n, 1)] * n
    first, last = 2.6, 1.6
    mid = max(1.6, (TOTAL - first - last) / (n - 2))
    return [first] + [mid] * (n - 2) + [last]


def _overlay_png(path: Path) -> None:
    """위·아래 글자만 있는 투명 PNG (Playwright로 한글 글꼴 그대로 사용)."""
    from playwright.sync_api import sync_playwright

    e = html.escape
    doc = f"""<!doctype html><html><head><meta charset="utf-8"><style>
*{{margin:0;padding:0;box-sizing:border-box}}
html,body{{width:{W}px;height:{H}px;background:transparent;
 font-family:'Noto Sans KR','Noto Sans CJK KR',sans-serif;color:#fff;word-break:keep-all}}
.top{{position:absolute;top:120px;left:0;right:0;text-align:center}}
.top .b{{font-size:44px;font-weight:900;letter-spacing:-1px}}
.top .s{{font-size:30px;opacity:.75;margin-top:10px}}
.bot{{position:absolute;bottom:150px;left:0;right:0;text-align:center}}
.bot .c{{display:inline-block;font-size:36px;font-weight:800;background:#ffcf33;color:#10162f;
 padding:16px 34px;border-radius:999px}}
.bot .h{{font-size:28px;opacity:.7;margin-top:22px}}
</style></head><body>
<div class="top"><div class="b">{e(BRAND)}</div><div class="s">지금 많이 읽는 뉴스, 15초 요약</div></div>
<div class="bot"><div class="c">저장해두고 나중에 보기</div><div class="h">{e(HANDLE)}</div></div>
</body></html>"""
    launch = {"executable_path": os.environ["CHROME_PATH"]} if os.environ.get("CHROME_PATH") else {}
    with sync_playwright() as p:
        b = p.chromium.launch(**launch)
        pg = b.new_page(viewport={"width": W, "height": H})
        pg.set_content(doc, wait_until="load")
        pg.wait_for_timeout(150)
        pg.screenshot(path=str(path), omit_background=True)
        b.close()


def _background(cover: np.ndarray, overlay: np.ndarray) -> np.ndarray:
    # 표지를 화면 가득 채우게 키운 뒤, 1/4 크기에서 강하게 흐리고 어둡게
    h, w = cover.shape[:2]
    s = max(W / w, H / h)
    big = cv2.resize(cover, (int(w * s) + 1, int(h * s) + 1), interpolation=cv2.INTER_LINEAR)
    y0, x0 = (big.shape[0] - H) // 2, (big.shape[1] - W) // 2
    big = big[y0:y0 + H, x0:x0 + W]
    small = cv2.resize(big, (W // 4, H // 4), interpolation=cv2.INTER_AREA)
    small = cv2.GaussianBlur(small, (0, 0), 12)
    bg = cv2.resize(small, (W, H), interpolation=cv2.INTER_LINEAR)
    bg = cv2.convertScaleAbs(bg, alpha=0.45, beta=0)
    # 글자 덮기 (알파 합성, 한 번만)
    a = overlay[:, :, 3:4].astype(np.float32) / 255.0
    bg = (overlay[:, :, :3].astype(np.float32) * a + bg.astype(np.float32) * (1 - a)).astype(np.uint8)
    return bg


def _ease(t: float) -> float:
    return 1 - (1 - min(max(t, 0.0), 1.0)) ** 3


def _frame(bg: np.ndarray, card: np.ndarray, local_t: float, dur: float, pop: bool,
           idx: int, n: int, global_t: float, starts: list[float], durs: list[float]) -> np.ndarray:
    f = bg.copy()
    base = 0.86 if not pop else 0.78 + 0.08 * _ease(local_t / 0.45)
    scale = base + 0.035 * (local_t / dur)  # 천천히 확대
    cw = int(W * scale)
    ch = int(card.shape[0] * cw / card.shape[1])
    img = cv2.resize(card, (cw, ch), interpolation=cv2.INTER_AREA)
    x, y = (W - cw) // 2, (H - ch) // 2 + 10
    f[y:y + ch, x:x + cw] = img
    # 진행 막대
    seg_w, gap, top = (W - 160 - gap_total(n)) // n, 8, 300
    for i in range(n):
        x0 = 80 + i * (seg_w + gap)
        cv2.rectangle(f, (x0, top), (x0 + seg_w, top + 6), (90, 90, 90), -1)
        p = 1.0 if i < idx else (min(1.0, (global_t - starts[i]) / durs[i]) if i == idx else 0.0)
        if p > 0:
            cv2.rectangle(f, (x0, top), (x0 + int(seg_w * p), top + 6), (255, 255, 255), -1)
    return f


def gap_total(n: int) -> int:
    return 8 * (n - 1)


def _audio(path: Path, total: float, starts: list[float]) -> None:
    sr = 44100
    t = np.arange(int(sr * total)) / sr
    # 잔잔한 화음 두 개를 번갈아 (A장조 → F#단조)
    chords = [(220.0, 277.18, 329.63, 440.0), (185.0, 220.0, 277.18, 369.99)]
    out = np.zeros_like(t)
    half = total / 2
    for k, ch in enumerate(chords):
        env = np.clip((t - k * half) / 0.8, 0, 1) * np.clip(((k + 1) * half + 0.8 - t) / 0.8, 0, 1)
        for f0 in ch:
            out += env * (np.sin(2 * math.pi * f0 * t) + 0.3 * np.sin(2 * math.pi * f0 * 2 * t))
    out *= 0.035
    # 장 넘길 때 짧은 '톡' 소리
    for s in starts[1:]:
        i0 = int(s * sr)
        tt = np.arange(int(0.12 * sr)) / sr
        click = 0.18 * np.sin(2 * math.pi * 1250 * tt) * np.exp(-tt * 40)
        out[i0:i0 + len(click)] += click[: max(0, len(out) - i0)]
    # 시작·끝 페이드
    fade = int(0.5 * sr)
    out[:fade] *= np.linspace(0, 1, fade)
    out[-fade:] *= np.linspace(1, 0, fade)
    pcm = np.clip(out, -1, 1)
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes((pcm * 32767).astype("<i2").tobytes())


def make_reel(image_paths: list[Path], out: Path) -> Path:
    cards = [cv2.imread(str(p), cv2.IMREAD_COLOR) for p in image_paths]
    if any(c is None for c in cards) or len(cards) < 2:
        raise RuntimeError("릴스용 카드 이미지를 읽지 못했습니다.")
    n = len(cards)
    durs = _durations(n)
    starts = [sum(durs[:i]) for i in range(n)]
    total = sum(durs)

    with tempfile.TemporaryDirectory() as td:
        ov_path = Path(td) / "overlay.png"
        _overlay_png(ov_path)
        overlay = cv2.imread(str(ov_path), cv2.IMREAD_UNCHANGED)
        bg = _background(cards[0], overlay)
        wav = Path(td) / "a.wav"
        _audio(wav, total, starts)

        out.parent.mkdir(parents=True, exist_ok=True)
        cmd = ["ffmpeg", "-y", "-loglevel", "error",
               "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
               "-i", str(wav),
               "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p",
               "-c:a", "aac", "-b:a", "128k", "-shortest", "-movflags", "+faststart", str(out)]
        proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
        frames = int(total * FPS)
        for fi in range(frames):
            gt = fi / FPS
            idx = max(i for i in range(n) if starts[i] <= gt)
            lt = gt - starts[idx]
            fr = _frame(bg, cards[idx], lt, durs[idx], idx == 0, idx, n, gt, starts, durs)
            # 다음 장으로 넘어가기 직전 FADE 초 동안 겹치기
            remain = durs[idx] - lt
            if idx + 1 < n and remain < FADE:
                a = 1 - remain / FADE
                nxt = _frame(bg, cards[idx + 1], 0.0, durs[idx + 1], False, idx + 1, n, gt, starts, durs)
                fr = cv2.addWeighted(fr, 1 - a, nxt, a, 0)
            proc.stdin.write(fr.tobytes())
        proc.stdin.close()
        if proc.wait() != 0:
            raise RuntimeError("ffmpeg 영상 만들기 실패")
    return out


def check_video(path: Path) -> None:
    import json

    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type,width,height:format=duration",
                        "-of", "json", str(path)], capture_output=True, text=True, check=True)
    d = json.loads(r.stdout)
    v = [s for s in d["streams"] if s["codec_type"] == "video"]
    if not v or (v[0]["width"], v[0]["height"]) != (W, H) or not 5 < float(d["format"]["duration"]) < 60:
        raise RuntimeError(f"영상 규격이 이상합니다: {d}")
