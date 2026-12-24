"""지식 쇼츠 영상 만들기: 대본+그림 코드(recipe) → AI 음성 + 배경음 + 1080x1920 mp4.

python knowledge/studio/build.py <recipe.json> <out.mp4>
"""
from __future__ import annotations

import base64
import json
import os
import subprocess
import sys
import tempfile
import wave
from pathlib import Path

import numpy as np

STUDIO = Path(__file__).resolve().parent
R = 44100
LEAD = 0.2
KINDS = {"chop", "drop", "bell", "air", "zap", "boom", "hum"}


def speak(sentences: list[str]) -> list[np.ndarray]:
    """문장별 AI 음성(Supertonic). 문장마다 따로 만들어 장면 시간을 정확히 맞춘다."""
    from supertonic import TTS

    tts = TTS(auto_download=True)
    style = tts.get_voice_style(voice_name=os.environ.get("KNOWLEDGE_VOICE") or "F1")
    sr = int(getattr(tts, "sample_rate", R))
    out = []
    for s in sentences:
        wav, dur = tts.synthesize(text=s, voice_style=style, lang="ko", total_steps=8, speed=1.05)
        a = np.asarray(wav, dtype=np.float64).reshape(-1)
        n = int(float(np.asarray(dur).reshape(-1)[0]) * sr)
        if 0 < n < len(a):
            a = a[:n]
        if sr != R:
            a = np.interp(np.linspace(0, len(a) - 1, int(len(a) * R / sr)), np.arange(len(a)), a)
        peak = np.abs(a).max()
        if not peak > 0 or len(a) < R // 3:
            raise RuntimeError(f"음성이 비어 있습니다: {s}")
        out.append(a * (0.85 / peak))
    return out


def timeline(voices: list[np.ndarray]) -> tuple[list[float], list[float], float]:
    starts, place = [0.0], [LEAD]
    t = LEAD + len(voices[0]) / R
    for v in voices[1:]:
        s = t + 0.2
        starts.append(round(s, 3))
        place.append(s + 0.08)
        t = s + 0.08 + len(v) / R
    total = round(max(t + 1.3, starts[-1] + 3.0) * 30) / 30
    return starts, place, total


def music(starts: list[float], total: float, sfx: list) -> np.ndarray:
    """장면마다 화음 + 알림음 + 효과음 (모두 코드로 만든 소리)."""
    rng = np.random.default_rng(3)
    n = int(R * total)
    m = np.zeros(n)
    hz = lambda k: 440 * 2 ** ((k - 69) / 12)
    tt = lambda d: np.arange(int(R * d)) / R

    def add(t, x, gain):
        i = max(0, int(t * R))
        x = x[:max(0, n - i)]
        m[i:i + len(x)] += x * gain

    def bell(k, d=1.6, dec=3.2):
        t = tt(d)
        f = hz(k)
        tone = np.sin(2 * np.pi * f * t) + .25 * np.sin(2 * np.pi * f * 2.01 * t) + .1 * np.sin(2 * np.pi * f * 3.02 * t)
        return tone * np.exp(-t * dec) * np.minimum(1, t / .004)

    def noise(d, lo):
        x = rng.standard_normal(int(R * d) + lo)
        x = np.convolve(x, np.ones(lo) / lo, "valid")[:int(R * d)]
        return x / np.abs(x).max()

    def sweep(f0, f1, d, dec):
        t = tt(d)
        return np.sin(2 * np.pi * np.cumsum(f0 + (f1 - f0) * t / d) / R) * np.exp(-t * dec) * np.minimum(1, t / .003)

    chords = [(57, 64, 69, 72), (53, 60, 65, 69), (55, 62, 67, 71), (48, 55, 64, 67), (57, 60, 64, 69), (48, 60, 64, 72)]
    dings = [(81, 88), (77, 84), (79, 86), (76, 84), (76, 72), (72, 76, 79, 84)]
    for i, s in enumerate(starts):
        d = (starts[i + 1] if i + 1 < len(starts) else total) - s + 0.6
        t = tt(d)
        env = np.minimum(1, t / .7) * np.minimum(1, (d - t) / .8)
        add(s, sum(np.sin(2 * np.pi * hz(k) * t + k) + .12 * np.sin(4 * np.pi * hz(k) * t) for k in chords[i % 6]) * env, .034)
        for j, k in enumerate(dings[i % 6]):
            add(s + .12 + j * .13, bell(k), .11)
    for s in (starts[1], starts[-1]):
        x = noise(1.0, 40)
        add(s - .5, x * np.sin(np.pi * np.linspace(0, 1, len(x))) ** 2, .22)

    for item in sfx or []:
        try:
            scene, off, kind = int(item[0]), float(item[1]), str(item[2])
            arg = float(item[3]) if len(item) > 3 else 1.0
            if kind not in KINDS or not 0 <= scene < len(starts):
                continue
            t0 = starts[scene] + max(0.0, min(off, 5.0))
            if kind == "zap":
                add(t0, noise(.28, 2) * np.exp(-tt(.28) * 18) * (rng.random(int(R * .28)) > .55), .7)
                add(t0, sweep(2600, 500, .12, 30), .3)
            elif kind == "boom":
                add(t0, sweep(150, 42, .8, 5), .5)
                add(t0, noise(.9, 14) * np.exp(-tt(.9) * 5), .3)
            elif kind == "hum":
                d = max(.5, min(arg, 4.0))
                t = tt(d)
                x = np.sin(2 * np.pi * 100 * t) + .5 * np.sin(2 * np.pi * 200 * t)
                add(t0, x * np.minimum(1, t / .4) * np.minimum(1, (d - t) / .4), .06)
            elif kind == "chop":
                add(t0, noise(.12, 4) * np.exp(-tt(.12) * 40), .5)
                add(t0, sweep(220, 70, .12, 28), .45)
            elif kind == "drop":
                add(t0, sweep(700, 1500, .09, 30), .3)
            elif kind == "air":
                x = noise(max(.3, min(arg, 3.0)), 30)
                add(t0, x * np.sin(np.pi * np.linspace(0, 1, len(x))) ** 2, .2)
            elif kind == "bell":
                add(t0, bell(min(100, max(60, arg if arg > 1 else 88)), 1.8, 2.6), .14)
        except (TypeError, ValueError, IndexError):
            continue
    m *= np.minimum(1, (total - np.arange(n) / R) / .8) * np.minimum(1, np.arange(n) / R / .15)
    x = np.tanh(m * 1.4)
    return x * (.66 / np.abs(x).max())


class Page:
    """그림 코드를 네트워크가 막힌 브라우저에서 연다."""

    def __init__(self, code: str, data: dict):
        from playwright.sync_api import sync_playwright

        if "</script" in code.lower():
            raise RuntimeError("그림 코드에 </script> 가 있습니다.")
        self._pw = sync_playwright().start()
        try:
            self._browser = self._pw.chromium.launch()
            ctx = self._browser.new_context(viewport={"width": 1080, "height": 1920})
            ctx.route("**/*", lambda route: route.abort())
            self.page = ctx.new_page()
            self.errors: list[str] = []
            self.page.on("pageerror", lambda e: self.errors.append(str(e)))
            html = (STUDIO / "engine.html").read_text("utf-8").replace("/*SCENE_CODE*/", code)
            self.page.set_content(html)
            self.page.evaluate("document.fonts.ready.then(()=>0)")
            if not self.errors and not self.page.evaluate("typeof SCENES!=='undefined' && SCENES.length===6"):
                self.errors.append("SCENES 배열(함수 6개)이 없습니다.")
            if not self.errors:
                self.page.evaluate("D=>window.boot(D)", data)
        except Exception:
            self.close()
            raise

    def shot(self, t: float) -> bytes:
        return base64.b64decode(self.page.evaluate("t=>window.draw(t)", t).split(",", 1)[1])

    def sfx(self) -> list:
        return self.page.evaluate("typeof SFX!=='undefined' ? SFX : []")

    def close(self) -> None:
        try:
            self._browser.close()
        except Exception:  # noqa: BLE001
            pass
        self._pw.stop()


def build(recipe_path: Path, out: Path) -> Path:
    r = json.loads(Path(recipe_path).read_text("utf-8"))
    voices = speak(r["narration"])
    starts, place, total = timeline(voices)
    data = {"captions": r["captions"], "tags": r["tags"], "starts": starts, "total": total}
    page = Page(r["code"], data)
    try:
        if page.errors:
            raise RuntimeError("그림 코드 오류: " + "; ".join(page.errors[:3]))
        bgm = music(starts, total, page.sfx())
        mix = bgm * 0.22
        for at, v in zip(place, voices):
            i = int(at * R)
            v = v[:max(0, len(mix) - i)]
            mix[i:i + len(v)] += v
        mix = np.clip(mix, -0.99, 0.99)
        out = Path(out)
        with tempfile.TemporaryDirectory() as tmp:
            wav = Path(tmp) / "a.wav"
            with wave.open(str(wav), "wb") as w:
                w.setparams((1, 2, R, 0, "NONE", ""))
                w.writeframes((mix * 32767).astype("<i2").tobytes())
            ff = subprocess.Popen(
                ["ffmpeg", "-y", "-loglevel", "error", "-f", "image2pipe", "-c:v", "mjpeg", "-framerate", "30", "-i", "-",
                 "-i", str(wav), "-vf", "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p",
                 "-af", "loudnorm=I=-16:TP=-1.5:LRA=11,aresample=44100",
                 "-c:v", "libx264", "-crf", "21", "-preset", "veryfast", "-colorspace", "bt709", "-color_primaries", "bt709",
                 "-color_trc", "bt709", "-color_range", "tv", "-c:a", "aac", "-b:a", "160k", "-ar", "44100",
                 "-t", f"{total:.3f}", "-movflags", "+faststart", str(out)], stdin=subprocess.PIPE)
            for f in range(round(total * 30)):
                ff.stdin.write(page.shot(f / 30))
            ff.stdin.close()
            if ff.wait():
                raise RuntimeError("영상 만들기 실패")
    finally:
        page.close()
    print(f"영상 완성: {out.name} {total:.1f}초 {out.stat().st_size:,}바이트")
    return out


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    build(Path(sys.argv[1]), Path(sys.argv[2]))
