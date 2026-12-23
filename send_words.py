"""매일 스페인어 단어를 카카오톡 '나와의 채팅'으로 보내는 스크립트.

사용법
  python send_words.py prepare   오늘 단어의 발음 MP3와 듣기 페이지(docs/)를 만듦
  python send_words.py send      카카오톡으로 보내고 진도를 저장

환경변수
  KAKAO_REST_API_KEY    카카오 앱의 REST API 키
  KAKAO_REFRESH_TOKEN   리프레시 토큰 (setup 워크플로가 저장)
  KAKAO_CLIENT_SECRET   (선택) 클라이언트 시크릿을 켜 둔 경우
  WORDS_PER_DAY         (선택) 하루 단어 수, 기본 10
  TTS_VOICE             (선택) 음성, 기본 es-ES-ElviraNeural (스페인 여성)
  PAGES_URL             (선택) 듣기 페이지 주소. 없으면 GitHub 저장소 이름으로 자동 계산
  DRY_RUN=1             (선택) 보내지 않고 메시지만 출력
"""
import csv
import html
import json
import os
import shutil
import sys
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
WORDS_FILE = os.path.join(HERE, "words.csv")
PROGRESS_FILE = os.path.join(HERE, "progress.json")
NEW_TOKEN_FILE = os.path.join(HERE, "new_refresh_token.txt")
DOCS = os.path.join(HERE, "docs")
KST = timezone(timedelta(hours=9))
MAX_CHARS = 190  # 카카오 텍스트 메시지 한도는 200자
WEEKDAYS = "월화수목금토일"
KEEP_DAYS = 30   # 듣기 페이지는 최근 30일치만 보관


# ---------- 공통 ----------

def load_state():
    with open(WORDS_FILE, encoding="utf-8") as f:
        words = list(csv.DictReader(f))
    progress = {"next": 0, "day": 1, "yesterday": []}
    if os.path.exists(PROGRESS_FILE):
        with open(PROGRESS_FILE, encoding="utf-8") as f:
            progress.update(json.load(f))
    n = int(os.environ.get("WORDS_PER_DAY", "10"))
    start = progress["next"] % len(words)
    today = [words[(start + i) % len(words)] for i in range(n)]
    return words, progress, start, n, today


def pages_url():
    if os.environ.get("PAGES_URL"):
        return os.environ["PAGES_URL"].rstrip("/")
    repo = os.environ.get("GITHUB_REPOSITORY", "")
    if "/" in repo:
        owner, name = repo.split("/", 1)
        return f"https://{owner.lower()}.github.io/{name}"
    return ""


# ---------- prepare: 발음 MP3 + 듣기 페이지 ----------

def make_audio(text, path):
    import asyncio
    import edge_tts

    voice = os.environ.get("TTS_VOICE", "es-ES-ElviraNeural")
    spoken = text.replace("¿", "").replace("?", "")

    async def run():
        await edge_tts.Communicate(spoken, voice, rate="-15%").save(path)

    asyncio.run(run())


def page_html(day, date_label, today):
    rows = []
    for i, w in enumerate(today, 1):
        rows.append(
            f'<li><button onclick="play({i - 1})" aria-label="듣기">▶</button>'
            f'<div><b>{html.escape(w["spanish"])}</b> <span class="p">[{html.escape(w["pron"])}]</span>'
            f'<br><span class="m">{html.escape(w["meaning"])}</span></div></li>'
        )
    files = json.dumps([f"{i:02d}.mp3" for i in range(1, len(today) + 1)])
    return f"""<!DOCTYPE html>
<html lang="ko"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Día {day} 발음 듣기</title>
<style>
body{{font-family:-apple-system,"Apple SD Gothic Neo","Malgun Gothic",sans-serif;max-width:520px;margin:0 auto;padding:20px;background:#fffaf0;color:#222}}
h1{{font-size:22px;margin:0}} .d{{color:#888;margin:4px 0 16px}}
.ctl{{display:flex;gap:8px;margin-bottom:16px}}
.ctl button{{flex:1;padding:12px;border:0;border-radius:10px;background:#c60b1e;color:#fff;font-size:16px}}
.ctl button.alt{{background:#f1bf00;color:#222}}
ul{{list-style:none;padding:0;margin:0}}
li{{display:flex;gap:12px;align-items:center;background:#fff;border-radius:12px;padding:12px;margin-bottom:8px;box-shadow:0 1px 3px #0001}}
li.on{{outline:3px solid #f1bf00}}
li button{{width:44px;height:44px;border-radius:50%;border:0;background:#c60b1e;color:#fff;font-size:16px;flex:none}}
b{{font-size:19px}} .p{{color:#888}} .m{{color:#444}}
</style></head><body>
<h1>🇪🇸 Día {day} 발음 듣기</h1><div class="d">{date_label}</div>
<div class="ctl"><button onclick="playAll()">▶ 전체 듣기</button><button class="alt" id="sp" onclick="toggleSpeed()">보통 속도</button></div>
<ul>{''.join(rows)}</ul>
<script>
const files={files};const audio=new Audio();let rate=1,queue=[];
function mark(i){{document.querySelectorAll('li').forEach((li,k)=>li.classList.toggle('on',k===i));}}
function play(i){{queue=[];start(i);}}
function start(i){{audio.src=files[i];audio.playbackRate=rate;mark(i);audio.play();}}
function playAll(){{queue=files.map((_,i)=>i);start(queue.shift());}}
audio.onended=()=>{{if(queue.length){{const n=queue.shift();setTimeout(()=>start(n),1200);}}else mark(-1);}};
function toggleSpeed(){{rate=rate===1?0.7:1;document.getElementById('sp').textContent=rate===1?'보통 속도':'천천히';}}
</script></body></html>"""


def prepare():
    _, progress, _, _, today = load_state()
    day = progress["day"]
    now = datetime.now(KST)
    folder = os.path.join(DOCS, f"day-{day}")
    os.makedirs(folder, exist_ok=True)
    for i, w in enumerate(today, 1):
        mp3 = os.path.join(folder, f"{i:02d}.mp3")
        if os.environ.get("DRY_RUN"):
            continue
        make_audio(w["spanish"], mp3)
    label = f"{now.year}.{now.month}.{now.day} ({WEEKDAYS[now.weekday()]})"
    with open(os.path.join(folder, "index.html"), "w", encoding="utf-8") as f:
        f.write(page_html(day, label, today))
    with open(os.path.join(DOCS, ".nojekyll"), "w"):
        pass
    # 오래된 페이지 정리
    for name in os.listdir(DOCS):
        if name.startswith("day-") and name[4:].isdigit() and int(name[4:]) <= day - KEEP_DAYS:
            shutil.rmtree(os.path.join(DOCS, name))
    print(f"docs/day-{day}/ 에 발음 페이지를 만들었어요.")


# ---------- send: 카카오톡 전송 ----------

def post(url, data, headers=None):
    body = urllib.parse.urlencode(data).encode()
    req = urllib.request.Request(url, data=body, headers=headers or {})
    req.add_header("Content-Type", "application/x-www-form-urlencoded;charset=utf-8")
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return json.loads(r.read().decode())
    except urllib.error.HTTPError as e:
        sys.exit(f"카카오 API 오류 {e.code}: {e.read().decode()}")


def get_access_token():
    data = {
        "grant_type": "refresh_token",
        "client_id": os.environ["KAKAO_REST_API_KEY"],
        "refresh_token": os.environ["KAKAO_REFRESH_TOKEN"],
    }
    if os.environ.get("KAKAO_CLIENT_SECRET"):
        data["client_secret"] = os.environ["KAKAO_CLIENT_SECRET"]
    res = post("https://kauth.kakao.com/oauth/token", data)
    # 리프레시 토큰 만료가 1개월 이내로 남으면 새 토큰이 함께 옴 → 워크플로가 Secret을 갱신
    if res.get("refresh_token"):
        with open(NEW_TOKEN_FILE, "w") as f:
            f.write(res["refresh_token"])
        print("새 리프레시 토큰을 받았어요. Secret을 갱신합니다.")
    return res["access_token"]


def send_text(token, text, url):
    template = {
        "object_type": "text",
        "text": text,
        "link": {"web_url": url, "mobile_web_url": url},
        "button_title": "🔊 발음 듣기",
    }
    res = post(
        "https://kapi.kakao.com/v2/api/talk/memo/default/send",
        {"template_object": json.dumps(template, ensure_ascii=False)},
        {"Authorization": f"Bearer {token}"},
    )
    if res.get("result_code") != 0:
        sys.exit(f"전송 실패: {res}")


def chunk(lines):
    """200자 한도에 맞게 줄 단위로 메시지를 나눔."""
    out, cur = [], ""
    for line in lines:
        candidate = f"{cur}\n{line}" if cur else line
        if len(candidate) > MAX_CHARS and cur:
            out.append(cur)
            cur = line
        else:
            cur = candidate
    if cur:
        out.append(cur)
    return out


def send():
    words, progress, start, n, today = load_state()
    day = progress["day"]
    base = pages_url()
    url = f"{base}/day-{day}/" if base else "https://www.spanishdict.com"

    now = datetime.now(KST)
    header = f"🇪🇸 오늘의 스페인어 Día {day}\n{now.month}/{now.day} ({WEEKDAYS[now.weekday()]})"
    lines = [header, ""]
    for i, w in enumerate(today, 1):
        lines.append(f"{i}. {w['spanish']} [{w['pron']}]\n   → {w['meaning']}")

    messages = chunk(lines)
    if progress["yesterday"]:
        quiz = "🔁 어제 단어, 뜻 기억나요?\n" + ", ".join(progress["yesterday"])
        messages.append(quiz[:MAX_CHARS])

    if os.environ.get("DRY_RUN"):
        print(f"링크: {url}")
        for m in messages:
            print(f"--- ({len(m)}자)\n{m}")
        return

    token = get_access_token()
    for m in messages:
        send_text(token, m, url)
    print(f"{len(messages)}개 메시지를 보냈어요.")

    with open(PROGRESS_FILE, "w", encoding="utf-8") as f:
        json.dump(
            {"next": (start + n) % len(words), "day": day + 1,
             "yesterday": [w["spanish"] for w in today]},
            f, ensure_ascii=False, indent=2,
        )


if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "send"
    {"prepare": prepare, "send": send}[mode]()
