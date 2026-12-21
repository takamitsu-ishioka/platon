# 公開用の入口（PLATON の対外の殻）の本体。platon_web_serve.sh から呼ぶ（単独では実行しない）。
# HTTP の POST /ask で {"question": "...", "name": "...", "token": "<32 桁の 16 進数>"} を受け、回数の上限を数え、
# 答える部品（argv の残り）に質問を stdin で渡す。答える部品の引数の後ろに、会話の番号と名前を足す。
#   会話の番号 = ext- と sha256(名前 + 合言葉) の頭 16 桁。合言葉は訪問者のブラウザーが作って覚えるので、
#   同じ名前を名乗っても、別のブラウザーからは別の会話になる。
# 答える部品の終了コード: 0 = 答えた、2 = 質問の誤り、3 = 残高不足（受け付けを止め、作者に知らせる）、ほか = 失敗
import datetime
import hashlib
import json
import re
import secrets
import subprocess
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

BASENAME = "platon_web_serve.sh"
port, allowed_origin, per_ip_limit, total_limit, notify_cmd = sys.argv[1:6]
answer_cmd = sys.argv[6:]
port, per_ip_limit, total_limit = int(port), int(per_ip_limit), int(total_limit)

JST = datetime.timezone(datetime.timedelta(hours=9))
MAX_BODY = 16_000
MAX_QUESTION_CHARS = 2000
ANSWER_TIMEOUT = 180
CLOSED_RETRY_SECONDS = 600  # 残高不足で閉じた後、この秒数が過ぎた最初の質問で、もう一度試す
BUSY = threading.BoundedSemaphore(2)  # 同時に答えるのは 2 件まで

lock = threading.Lock()
state = {"day": None, "salt": None, "per_ip": {}, "total": 0, "closed_at": None}

# 作者に直接聞く先: 専門家は掲示板、そうでない人は作ったひとのページ（2026-12-21 山田が決定）
CONTACT = ("専門家の方は[掲示板](https://github.com/takamitsu-ishioka/jibundev/discussions)、"
           "そうでない方は[作ったひと](https://jibundev.starship.jp/author.html)のページの連絡先へどうぞ。")
MESSAGES = {
    "closed": "今は受け付けを止めています。" + CONTACT,
    "total": "今日の受け付けは終わりました（1 日 {n} 問まで）。明日また来るか、" + CONTACT,
    "per_ip": "今日の質問は {n} 問までです。明日また来るか、" + CONTACT,
    "busy": "ほかの質問に答えています。少し待ってから、もう一度送ってください。",
    "bad": "質問を受け取れませんでした（空か、長すぎます。{n} 字まで）。",
    "name": "名前を書いてください（32 字まで）。",
    "fail": "答えを作れませんでした。少し待ってから、もう一度送ってください。",
}


def log(msg):
    now = datetime.datetime.now(JST).strftime("%Y-%m-%d %H:%M:%S")
    print(f"{now} {BASENAME}: {msg}", file=sys.stderr, flush=True)


def notify(text):
    # 作者に知らせる。失敗しても受け付けには影響させない
    try:
        subprocess.run([notify_cmd, text], timeout=30, check=False,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except Exception as e:  # noqa: BLE001
        log(f"notify failed: {e}")


def roll_day():
    # 日付（JST）が変わったら数え直す。IP は保存せず、その日だけの塩で混ぜたハッシュで数える
    today = datetime.datetime.now(JST).date()
    if state["day"] != today:
        state.update(day=today, salt=secrets.token_bytes(16), per_ip={}, total=0)


def take_quota(ip):
    """数えてよければ None、断るなら理由を返す。"""
    with lock:
        roll_day()
        if state["closed_at"] is not None:
            elapsed = (datetime.datetime.now(JST) - state["closed_at"]).total_seconds()
            if elapsed < CLOSED_RETRY_SECONDS:
                return "closed"
        if state["total"] >= total_limit:
            return "total"
        key = hashlib.sha256(state["salt"] + ip.encode()).hexdigest()
        if state["per_ip"].get(key, 0) >= per_ip_limit:
            return "per_ip"
        state["per_ip"][key] = state["per_ip"].get(key, 0) + 1
        state["total"] += 1
        return None


def remaining(ip):
    # その IP が今日あと何問聞けるか（全体の残りが少なければ、そちらに合わせる）。数えはしない
    with lock:
        roll_day()
        key = hashlib.sha256(state["salt"] + ip.encode()).hexdigest()
        return max(0, min(per_ip_limit - state["per_ip"].get(key, 0), total_limit - state["total"]))


def give_back(ip):
    # 答えられなかった質問は数えない
    with lock:
        key = hashlib.sha256(state["salt"] + ip.encode()).hexdigest()
        if state["per_ip"].get(key, 0) > 0:
            state["per_ip"][key] -= 1
        if state["total"] > 0:
            state["total"] -= 1


class Handler(BaseHTTPRequestHandler):
    server_version = "platon"
    sys_version = ""

    def log_message(self, fmt, *args):
        pass  # 標準のログは IP を書くので出さない

    def client_ip(self):
        # TLS を受け持つ前段（同じ機械の上）からだけ、X-Forwarded-For を信じる
        peer = self.client_address[0]
        fwd = self.headers.get("X-Forwarded-For", "")
        if peer in ("127.0.0.1", "::1") and fwd:
            return fwd.split(",")[-1].strip()
        return peer

    def send_json(self, code, body):
        data = json.dumps(body, ensure_ascii=False).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Access-Control-Allow-Origin", allowed_origin)
        self.send_header("Vary", "Origin")
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)

    def do_OPTIONS(self):
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", allowed_origin)
        self.send_header("Access-Control-Allow-Methods", "GET, POST")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.send_header("Access-Control-Max-Age", "86400")
        self.end_headers()

    def do_GET(self):
        if self.path == "/quota":
            return self.send_json(200, {"remaining": remaining(self.client_ip()), "limit": per_ip_limit})
        self.send_json(404, {"error": "not_found"})

    def do_POST(self):
        if self.path != "/ask":
            return self.send_json(404, {"error": "not_found"})
        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            length = -1
        if length <= 0 or length > MAX_BODY:
            return self.send_json(400, {"error": "bad", "message": MESSAGES["bad"].format(n=MAX_QUESTION_CHARS)})
        try:
            body = json.loads(self.rfile.read(length))
            question = str(body.get("question", "")).strip()
            name = str(body.get("name", "")).strip()
            token = str(body.get("token", ""))
        except (ValueError, AttributeError):
            question = name = token = ""
        if not question or len(question) > MAX_QUESTION_CHARS:
            return self.send_json(400, {"error": "bad", "message": MESSAGES["bad"].format(n=MAX_QUESTION_CHARS)})
        if not name or len(name) > 32 or re.search(r"[\x00-\x1f\x7f]", name) or not re.fullmatch(r"[0-9a-f]{32}", token):
            return self.send_json(400, {"error": "name", "message": MESSAGES["name"]})
        conv_id = "ext-" + hashlib.sha256((name + "\0" + token).encode()).hexdigest()[:16]

        ip = self.client_ip()
        reason = take_quota(ip)
        if reason:
            n = per_ip_limit if reason == "per_ip" else total_limit
            log(f"refused: {reason}")
            return self.send_json(429 if reason in ("per_ip", "total") else 503,
                                  {"error": reason, "message": MESSAGES[reason].format(n=n),
                                   "remaining": remaining(ip), "limit": per_ip_limit})
        if not BUSY.acquire(blocking=False):
            give_back(ip)
            return self.send_json(503, {"error": "busy", "message": MESSAGES["busy"]})
        try:
            r = subprocess.run(answer_cmd + [conv_id, name], input=question, capture_output=True, text=True,
                               timeout=ANSWER_TIMEOUT, check=False)
        except subprocess.TimeoutExpired:
            give_back(ip)
            log("answer timed out")
            return self.send_json(504, {"error": "fail", "message": MESSAGES["fail"]})
        finally:
            BUSY.release()

        # 答える部品の stderr（使ったトークン・費用）は、そのまま運用のログへ。質問と答えは残さない
        for line in r.stderr.splitlines():
            if "usage: input=" in line:
                log(line)
        if r.returncode == 0:
            with lock:
                state["closed_at"] = None
                total = state["total"]
            log(f"answered ({total}/{total_limit} today)")
            return self.send_json(200, {"answer": r.stdout.strip(), "remaining": remaining(ip), "limit": per_ip_limit})
        give_back(ip)
        if r.returncode == 3:
            with lock:
                first = state["closed_at"] is None
                state["closed_at"] = datetime.datetime.now(JST)
            log("closed: credit balance is too low")
            if first:
                notify("JibunDev Ghost: API の残高が尽きました。Claude Console でクレジットを足してください。")
            return self.send_json(503, {"error": "closed", "message": MESSAGES["closed"]})
        if r.returncode == 2:
            return self.send_json(400, {"error": "bad", "message": MESSAGES["bad"].format(n=MAX_QUESTION_CHARS)})
        log(f"answer failed with exit code {r.returncode}")
        return self.send_json(502, {"error": "fail", "message": MESSAGES["fail"]})


def main():
    httpd = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    log(f"listening on 127.0.0.1:{port} (origin {allowed_origin}, {per_ip_limit}/ip/day, {total_limit}/day)")
    print(f"Next: put a TLS proxy in front of 127.0.0.1:{port} and POST JSON to /ask", file=sys.stderr, flush=True)
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        log("stopped")


main()
