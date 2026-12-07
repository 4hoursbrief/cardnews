"""30초 배경음과 효과음을 직접 만듦 (저작권 있는 음악을 쓰지 않음)."""
import wave

import numpy as np

R, T = 44100, 30.0
CHORDS = {"hall": [(48, 55, 64, 67), (45, 52, 60, 64), (41, 48, 57, 60), (43, 50, 59, 62)],
          "bath": [(50, 57, 66, 69), (47, 54, 62, 66), (43, 50, 59, 62), (45, 52, 61, 64)],
          "living": [(53, 60, 69, 72), (50, 57, 65, 69), (46, 53, 62, 65), (48, 55, 64, 67)]}


def make(path, theme):
    n = int(R * T)
    m, rng = np.zeros(n), np.random.default_rng(3)
    hz = lambda k: 440 * 2 ** ((k - 69) / 12)

    def add(t, s, g):
        i = int(t * R)
        s = s[:max(0, n - i)]
        m[i:i + len(s)] += s * g

    def tone(f, d, dec, h=(1, .3, .08)):
        t = np.arange(int(R * d)) / R
        return sum(a * np.sin(2 * np.pi * f * (k + 1) * t) for k, a in enumerate(h)) * np.exp(-t * dec) * np.minimum(1, t / .006)

    def noise(d, w, env):
        k = int(R * d)
        x = np.convolve(rng.standard_normal(k + w), np.ones(w) / w, "valid")[:k]
        return x / abs(x).max() * env(np.linspace(0, 1, k))

    room = {"entry": "hall", "bedroom": "bath", "kitchen": "living"}.get(theme["room"], theme["room"])
    for i, ch in enumerate((CHORDS[room] * 3)[:9]):
        t = np.arange(int(R * 4.4)) / R
        e = np.minimum(1, t / .9) * np.minimum(1, (4.4 - t) / .9)
        add(i * 3.6, sum(np.sin(2 * np.pi * hz(k) * t + k) + .25 * np.sin(4 * np.pi * hz(k) * t) for k in ch) * e, .022)
        for j, k in enumerate([ch[1], ch[2], ch[3], ch[2]]):
            add(i * 3.6 + j * .9, tone(hz(k + 12), 1.6, 3.2), .045)
    for a, b, k in [(.2, 2.4, 10), (27, 29.1, 14)]:
        for i in range(1, k + 1):
            add(a + (b - a) * i / k - .02, noise(.09, 40, lambda u: np.exp(-u * 7)), .10)
    for t in (4.2, 7.9, 8.95):
        add(t, tone(170, .3, 16), .18)
    add(10.95, tone(140, .3, 16), .3)
    for j, k in enumerate((76, 79, 84)):
        add(11.15 + j * .09, tone(hz(k), 1.4, 4), .11)
    for t, k in ((14.2, 76), (18.1, 79), (21.1, 74), (24.1, 81), (27.75, 79)):
        add(t, tone(hz(k), 1.0, 5), .18)
    m *= np.minimum(1, (T - np.arange(n) / R) / 1.2)
    m = np.tanh(m * 1.5)
    m *= .7 / abs(m).max()
    with wave.open(str(path), "wb") as w:
        w.setparams((1, 2, R, 0, "NONE", ""))
        w.writeframes((m * 32767).astype("<i2").tobytes())
