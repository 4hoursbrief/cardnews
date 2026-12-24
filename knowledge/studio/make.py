"""지식 쇼츠 미리 만들기: 앞으로 AHEAD 일 중 비어 있는 날의 대본·그림을 만들어 목록에 넣는다. 게시는 하지 않는다.

주제 고르기(검색) → 사실 확인(검색) → 그림 코드 → 화면 점검 → knowledge/studio/made/<날짜>.json
SAMPLE=true 면 1편만 만들어 studio/out/ 에 영상까지 뽑고, 목록은 바꾸지 않는다.
"""
from __future__ import annotations

import base64
import json
import os
import re
import subprocess
import sys
import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path

STUDIO = Path(__file__).resolve().parent
KNOW = STUDIO.parent
PLAN = KNOW / "schedule.json"
MADE = STUDIO / "made"
KST = timezone(timedelta(hours=9))
AHEAD = int(os.environ.get("AHEAD") or 7)
MAX_MAKE = int(os.environ.get("MAX_MAKE") or 2)
SAMPLE = os.environ.get("SAMPLE", "false").lower() == "true"
sys.path.insert(0, str(STUDIO))

WRITE = """너는 인스타그램 '생활 과학' 지식 쇼츠 작가다. 일상에서 한 번쯤 궁금했던 현상을 20초 안에 설명한다.
규칙:
- WebSearch로 사실을 확인하고 쓴다. 믿을 만한 출처(공공기관·대학·백과사전·과학 매체) 2곳 이상에서 일치하는 내용만 쓴다.
- 확실하지 않거나 학설이 갈리는 내용, 질병 예방·치료 효과, 따라 하면 위험한 실험, 정치·사건사고·실존 인물 주제는 쓰지 않는다.
- 이미 다룬 주제와 겹치지 않는 새 주제를 고른다. 게시일의 계절에 어울리면 좋다.
- narration: 정확히 6문장, 각 문장 35자 이내, 말하듯 쉬운 존댓말(~요). 1번은 궁금증을 주는 질문, 2~5번은 원리를 한 단계씩, 6번은 바로 써먹는 팁이나 주의점.
- captions: 장면 6개의 [윗줄, 아랫줄]. 한 줄 12자 이내. 같은 순서 narration 의 요지. 맞춤법에 맞는 자연스러운 표준어로 쓰고 줄임말(끌당김 등)은 쓰지 않는다.
- tags: 장면 6개의 짧은 낱말(8자 이내) 또는 "".
- post_caption: 본문 2~3문장, 150자 이내.  hashtags: 5개 이내.
출력은 JSON 하나만:
{"topic":"","narration":["","","","","",""],"captions":[["",""],["",""],["",""],["",""],["",""],["",""]],"tags":["","","","","",""],"post_caption":"","hashtags":["#"],"sources":["https://"]}"""

CHECK = """아래 지식 영상 대본의 주장(자막·본문 포함)을 WebSearch로 하나씩 확인해라.
틀렸거나, 지나치게 단정적이거나, 믿을 만한 출처로 확인되지 않는 주장이 하나라도 있으면 ok=false.
맞춤법이 틀렸거나 어색한 말·줄임말이 자막이나 대본에 있어도 ok=false.
JSON 하나만: {"ok": true, "problems": []}"""

DRAW = """너는 HTML canvas 애니메이션 작가다. 6장면 지식 영상의 그림 코드를 만든다.
틀이 배경, 위쪽 큰 자막(y 340~600), 아래 라벨(y≈1545), 장면 전환을 이미 그린다. 너는 가운데 그림만 그린다.
- 그림 영역은 x 90~990, y 660~1460. 글자는 되도록 쓰지 않는다(꼭 필요하면 label(), 40px 이상).
- 정의할 것:
  const BG=[[r,g,b],[r,g,b],[r,g,b]]  // 위·가운데·아래 배경색. 위는 어둡게(흰 글자), y≈530 은 중간 밝기(진남색 글자+흰 테두리)
  const FX='dust'  // 'snow' | 'dust' | 'stars'
  const SCENES=[(u,p,t)=>{...}, ... 모두 6개]  // u=장면 시작 뒤 초, p=장면 진행 0~1, t=전체 시간
  const SFX=[[장면0~5, 장면 안 초, 'chop'|'drop'|'bell'|'air'|'zap'|'boom'|'hum', 값]]
- 쓸 수 있는 것: g(2D context), W,H,CX(540),CY(1090),RAD(430),TAU, cl,lerp,ramp(t,a,b),io,out,back,span(t,a,b), rnd(), rgb(c,a), canvas(w,h), sphere(r,light,dark), glow([r,g,b],r), SOFT, WARM, FLAKE, dot(img,x,y,r,a), circle(x,y,r,fill,a), ring(x,y,r,color,width,a), rr(x,y,w,h,r,fill,stroke,lw), path(svgPathString,fill,stroke,lw), label(text,x,y,size,color), lens(scale,alpha,drawFn,fill,y) (확대 원, drawFn 안의 원점은 원 중심).
- 위 이름들은 다시 선언하지 않는다. 외부 이미지·글꼴·네트워크·Math.random 금지(rnd 사용). g.save() 하면 g.restore().
- 장면마다 내레이션이 소리 없이도 이해되는 구체적인 그림을 크고 단순하고 귀엽게 그리고, 계속 움직이게 한다. 같은 물건은 함수로 만들어 재사용한다.
출력은 ```js 코드 블록 하나만."""

REVIEW = """지식 영상 6개 장면의 정지 화면이다(순서대로). 심각한 문제만 지적해라:
빈 화면이나 그림이 거의 없음, 무엇을 그렸는지 알아보기 어려움, 그림이 자막을 가려 글자가 안 읽힘, 화면 밖으로 크게 잘림, 내레이션과 전혀 다른 그림.
JSON 하나만: {"ok": true, "problems": ["장면 n: ..."]}"""


def claude(prompt: str, web: bool = False, images: list[bytes] | None = None) -> str:
    """구독 토큰으로 Claude Code CLI 호출. 도구는 검색만(파일·명령 실행 없음)."""
    cmd = ["claude", "-p", "--strict-mcp-config", "--tools", "WebSearch" if web else ""]
    if web:
        cmd += ["--allowedTools", "WebSearch"]
    if os.environ.get("KNOWLEDGE_MODEL"):
        cmd += ["--model", os.environ["KNOWLEDGE_MODEL"]]
    env = {k: v for k, v in os.environ.items() if k != "ANTHROPIC_API_KEY"}
    if images:
        cmd += ["--input-format", "stream-json", "--output-format", "stream-json", "--verbose"]
        content = [{"type": "text", "text": prompt}] + [
            {"type": "image", "source": {"type": "base64", "media_type": "image/jpeg", "data": base64.b64encode(i).decode()}}
            for i in images]
        stdin = json.dumps({"type": "user", "message": {"role": "user", "content": content}}) + "\n"
    else:
        cmd += ["--output-format", "text"]
        stdin = prompt
    with tempfile.TemporaryDirectory() as tmp:
        r = subprocess.run(cmd, input=stdin, capture_output=True, text=True, timeout=900, env=env, cwd=tmp)
    if r.returncode != 0:
        raise RuntimeError(f"claude CLI 실패: {(r.stderr or r.stdout).strip()[-500:]}")
    if not images:
        return r.stdout
    for line in reversed(r.stdout.splitlines()):
        try:
            d = json.loads(line)
        except ValueError:
            continue
        if d.get("type") == "result":
            return str(d.get("result", ""))
    raise RuntimeError("claude CLI 결과가 없습니다.")


def as_json(text: str) -> dict:
    m = re.search(r"\{.*\}", text, re.S)
    if not m:
        raise ValueError("JSON 없음")
    return json.loads(m.group(0))


def as_code(text: str) -> str:
    m = re.search(r"```(?:js|javascript)?\s*\n(.*?)```", text, re.S)
    if not m:
        raise ValueError("코드 블록 없음")
    return m.group(1)


def shape_problems(s: dict) -> list[str]:
    p = []
    if len(s.get("narration", [])) != 6 or any(not 5 <= len(x) <= 45 for x in s.get("narration", [])):
        p.append("narration 은 45자 이내 6문장이어야 함")
    caps = s.get("captions", [])
    if len(caps) != 6 or any(len(c) != 2 or any(not 1 <= len(x) <= 14 for x in c) for c in caps):
        p.append("captions 는 [윗줄, 아랫줄] 6개, 한 줄 14자 이내여야 함")
    if len(s.get("tags", [])) != 6:
        p.append("tags 는 6개여야 함")
    if not s.get("topic") or not s.get("post_caption") or len(s.get("sources", [])) < 2:
        p.append("topic, post_caption, sources(2개 이상) 필요")
    return p


def write_script(date: str, used: list[str]) -> dict | None:
    base = f"{WRITE}\n\n게시일: {date}\n이미 다룬 주제:\n- " + "\n- ".join(used)
    prompt = base
    for _ in range(3):
        script = as_json(claude(prompt, web=True))
        problems = shape_problems(script)
        if not problems:
            verdict = as_json(claude(f"{CHECK}\n\n{json.dumps(script, ensure_ascii=False)}", web=True))
            if verdict.get("ok") is True:
                return script
            problems = verdict.get("problems", ["사실 확인 실패"])
        print("  대본 다시 쓰기:", len(problems), "건")
        prompt = (f"{base}\n\n직전 대본:\n{json.dumps(script, ensure_ascii=False)}\n\n문제:\n- " + "\n- ".join(map(str, problems))
                  + "\n문제를 고치거나, 고칠 수 없으면 다른 주제로 다시 써라.")
    return None


def draw_code(script: dict) -> str | None:
    from build import Page

    example = (STUDIO / "example.js").read_text("utf-8")
    scenes = "\n".join(f"장면{i}: {n}  (자막: {' '.join(c)} / 라벨: {tg})"
                       for i, (n, c, tg) in enumerate(zip(script["narration"], script["captions"], script["tags"])))
    base = f"{DRAW}\n\n[예시 — 다른 주제의 코드]\n```js\n{example}```\n\n[이번 영상: {script['topic']}]\n{scenes}"
    prompt = base
    starts = [i * 3.3 for i in range(6)]
    data = {"captions": script["captions"], "tags": script["tags"], "starts": starts, "total": 20.0}
    for attempt in range(3):
        code = ""
        try:
            code = as_code(claude(prompt))
            page = Page(code, data)
            try:
                if page.errors:
                    raise RuntimeError("; ".join(page.errors[:3]))
                for s in starts:
                    for off in (0.05, 0.8, 1.6, 3.2):
                        page.shot(s + off)
                stills = [page.shot(s + 2.4) for s in starts]
            finally:
                page.close()
            review = as_json(claude(f"{REVIEW}\n\n내레이션:\n{scenes}", images=stills))
            if review.get("ok") is True:
                return code
            problems = "; ".join(map(str, review.get("problems", []))) or "화면 점검 실패"
        except Exception as e:  # noqa: BLE001
            problems = str(e)[:800]
        print(f"  그림 다시 만들기({attempt + 1}): {problems[:200]}")
        prompt = f"{base}\n\n직전 코드:\n```js\n{code}```\n\n문제: {problems}\n고친 전체 코드를 다시 출력해라."
    return None


def main() -> None:
    plan = json.loads(PLAN.read_text("utf-8")) if PLAN.exists() else {}
    used = [v["caption"].split("\n")[0] for v in plan.values()]
    today = datetime.now(KST).date()
    dates = [str(today + timedelta(days=i)) for i in range(1, 60)]
    empty = [d for d in dates if d not in plan]
    todo = empty[:1] if SAMPLE else [d for d in empty if d <= str(today + timedelta(days=AHEAD))][:MAX_MAKE]
    print("만들 날짜:", todo or "없음(충분히 채워져 있음)")
    made = 0
    for date in todo:
        print(f"▶ {date}")
        script = write_script(date, used)
        if not script:
            print("::warning::대본이 사실 확인을 통과하지 못해 건너뜀")
            continue
        code = draw_code(script)
        if not code:
            print("::warning::그림이 점검을 통과하지 못해 건너뜀")
            continue
        recipe = {**script, "code": code}
        tags = " ".join(script.get("hashtags", [])[:5])
        caption = (f"{script['narration'][0]}\n\n{script['post_caption']}\n\n"
                   f"내레이션은 AI 음성(Supertonic)이에요.\n\n{tags}")[:2200]
        if SAMPLE:
            from build import build
            out = STUDIO / "out"
            out.mkdir(exist_ok=True)
            (out / "sample.json").write_text(json.dumps({**recipe, "post": caption}, ensure_ascii=False, indent=1), "utf-8")
            build(out / "sample.json", out / "sample.mp4")
        else:
            MADE.mkdir(exist_ok=True)
            (MADE / f"{date}.json").write_text(json.dumps(recipe, ensure_ascii=False, indent=1), "utf-8")
            plan[date] = {"recipe": f"studio/made/{date}.json", "thumb_ms": 1000, "caption": caption}
            PLAN.write_text(json.dumps(dict(sorted(plan.items())), ensure_ascii=False, indent=1), "utf-8")
        used.append(script["topic"])
        made += 1
        print(f"  완료: {script['topic']}")
    if todo and not made:
        raise SystemExit("한 편도 만들지 못했습니다.")


if __name__ == "__main__":
    main()
