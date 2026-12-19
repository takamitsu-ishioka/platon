# platon_file_interface.sh から呼ぶ。説明はそちらに書く。
import os, stat, subprocess, sys
from pathlib import Path
from urllib.parse import unquote_to_bytes, urlsplit

LIMIT = 100_000   # Ghost は質問を 1 つの引数で渡すので、Linux の上限（128 KiB）より小さくする
unix_filter, exchange, *ghost_args = sys.argv[1:]


def stop(message, next_step):
    print(f"platon_file_interface: {message}\nNext: {next_step}", file=sys.stderr)
    sys.exit(1)


def path_in_exchange(uri, root):
    """URI を、受け渡しフォルダーから見た名前の並びに直す。"""
    u = urlsplit(uri)
    if u.scheme != "file" or u.netloc not in ("", "localhost") or u.query or u.fragment:
        stop(f"not a file URI on this PC: {uri!r}", "give file:///<absolute path>, with special characters percent-encoded")
    path = os.fsdecode(unquote_to_bytes(u.path))
    for base in {root, os.path.abspath(exchange)}:   # フォルダー自身がリンクのとき、どちらの書き方でも受ける
        if path.startswith(base.rstrip("/") + "/"):
            names = path[len(base.rstrip("/")) + 1:].split("/")
            if "\0" not in path and all(n not in ("", ".", "..") for n in names):
                return names
    stop("the file is outside the exchange folder", f"put the question under {root} and give its URI")


lines = sys.stdin.read(10_000).split("\n")
uri = lines[0].strip()
if not uri or any(l.strip() for l in lines[1:]):
    stop("give exactly one URI on stdin", "echo 'file:///...' | platon_file_interface.sh ...")
root = os.path.realpath(exchange)
try:
    names = path_in_exchange(uri, root)
except ValueError:
    stop(f"broken URI: {uri!r}", "give file:///<absolute path>")
answer_name = names[-1] + ".answer.md"

try:   # 1 段ずつ、リンクをたどらずに開く。確かめた後で差し替えられても、外のファイルは開かない
    folder = os.open(root, os.O_RDONLY | os.O_DIRECTORY)
    for n in names[:-1]:
        folder = os.open(n, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=folder)
    with open(os.open(names[-1], os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=folder), "rb") as f:
        info = os.fstat(f.fileno())
        if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
            stop("not a plain file (a folder, a device, or a file with another hard link)", "put a plain text file")
        question = f.read(LIMIT + 1)
except OSError as ex:
    stop(f"cannot open the question: {ex.strerror}", "check the name; links are not followed")
if len(question) > LIMIT:
    stop(f"the question is larger than {LIMIT} bytes", "make it shorter")
try:
    text = question.decode("utf-8")
except UnicodeDecodeError:
    stop("the question is not UTF-8 text", "save it as UTF-8")
if not text.strip() or "\0" in text:
    stop("the question is empty or is not text", "write the question in the file")
if answer_name in os.listdir(folder):
    stop(f"already answered: {answer_name}", "read that file, or put the question under a new name to ask again")

answer_uri = Path(root, *names[:-1], answer_name).as_uri()
print(f"platon_file_interface: input {uri}\nplaton_file_interface: output {answer_uri}", file=sys.stderr, flush=True)
r = subprocess.run([unix_filter, *ghost_args], input=question, stdout=subprocess.PIPE)
if r.returncode:
    print("platon_file_interface: Ghost gave no answer; no file was written\nNext: read the messages above", file=sys.stderr)
    sys.exit(r.returncode if r.returncode > 0 else 1)
part = f".{os.getpid()}.part"   # 書き終えてから名前を付ける。途中の答えを読ませない
with open(os.open(part, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o644, dir_fd=folder), "wb") as f:
    f.write(r.stdout)
try:
    os.link(part, answer_name, src_dir_fd=folder, dst_dir_fd=folder)
except OSError as ex:
    sys.stderr.buffer.write(r.stdout)
    stop(f"cannot write {answer_name}: {ex.strerror}; the answer is shown above", "put the question under a new name to ask again")
finally:
    os.unlink(part, dir_fd=folder)
print(answer_uri)
print("platon_file_interface: done. Next: open the answer URI", file=sys.stderr)
