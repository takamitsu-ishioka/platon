"""Tests for scripts/platon_file_interface.sh with a fake Ghost (no network, no LLM)."""
import os
import subprocess
import tempfile
import unittest
from pathlib import Path

ENTRY = Path(__file__).resolve().parents[1] / "scripts" / "platon_file_interface.sh"
FAKE = '#!/bin/bash\necho called >> "$CALLS"\nprintf "%s\\n" "$@"\ncat\nexit "${FAKE_RC:-0}"\n'


class FileInterfaceTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.top = Path(tmp.name).resolve()
        self.box = self.top / "box"
        self.box.mkdir()
        self.secret = self.top / "secret.txt"
        self.secret.write_text("SECRET")
        self.calls = self.top / "calls"
        self.ghost = self.top / "ghost_ask.sh"
        self.ghost.write_text(FAKE)
        self.ghost.chmod(0o755)

    def ask(self, uri, rc="0", name="yamada", box=None):
        argv = [str(ENTRY), str(box or self.box), name, str(self.ghost), "target dir", "sonnet", "persona"]
        return subprocess.run(argv, input=uri.encode(), capture_output=True,
                              env={**os.environ, "FAKE_RC": rc, "CALLS": str(self.calls)})

    def refused(self, uri, **kw):
        before = sorted(self.box.rglob("*"))
        r = self.ask(uri, **kw)
        self.assertEqual((r.returncode, r.stdout), (1, b""), uri)
        self.assertNotIn(b"SECRET", r.stderr)
        self.assertFalse(self.calls.exists(), uri)
        self.assertEqual(sorted(self.box.rglob("*")), before)

    def test_question_file_becomes_answer_file(self):
        folder = self.box / "山田 の"
        folder.mkdir()
        q = folder / "質問 1.txt"
        q.write_text("1 行目\n  $(id) `id` \"'")
        r = self.ask(q.as_uri() + "\n")
        self.assertEqual(r.returncode, 0, r.stderr.decode())
        a = folder / "質問 1.txt.answer.md"
        self.assertEqual(r.stdout.decode(), a.as_uri() + "\n")
        self.assertEqual(a.read_text(), "ext-yamada\ntarget dir\nsonnet\npersona\n" + q.read_text())
        self.assertEqual(sorted(p.name for p in folder.iterdir()), [q.name, a.name])

    def test_an_answer_is_never_overwritten(self):
        q = self.box / "q.txt"
        q.write_text("q")
        (self.box / "q.txt.answer.md").write_text("first")
        self.refused(q.as_uri())
        self.assertEqual((self.box / "q.txt.answer.md").read_text(), "first")

    def test_files_outside_are_not_opened(self):
        (self.box / "link.txt").symlink_to(self.secret)
        (self.box / "dir").symlink_to(self.top)
        os.link(self.secret, self.box / "hard.txt")
        near = self.top / "box2"
        near.mkdir()
        (near / "q.txt").write_text("SECRET")
        b = self.box.as_uri()
        for uri in (self.secret.as_uri(), b + "/../secret.txt", b + "/%2e%2e/secret.txt", b + "/..%2fsecret.txt",
                    b + "/link.txt", b + "/dir/secret.txt", b + "/hard.txt", (near / "q.txt").as_uri(), b, b + "/"):
            self.refused(uri)

    def test_other_uris_are_refused(self):
        (self.box / "q.txt").write_text("q")
        u = (self.box / "q.txt").as_uri()
        for uri in ("", "https://example.com/q.txt", str(self.box / "q.txt"), u.replace("file://", "file://host"),
                    u + "?x=1", u + "#x", u + "%00", u + "\n" + u, "file://["):
            self.refused(uri)

    def test_only_short_text_is_a_question(self):
        os.mkfifo(self.box / "fifo")
        (self.box / "folder").mkdir()
        for name, data in (("empty", b" \n"), ("binary", b"\xff\xfe"), ("nul", b"a\0b"), ("big", b"a" * 100_001)):
            (self.box / name).write_bytes(data)
        for name in ("fifo", "folder", "empty", "binary", "nul", "big", "missing"):
            self.refused((self.box / name).as_uri())

    def test_no_answer_file_when_ghost_fails(self):
        q = self.box / "q.txt"
        q.write_text("q")
        r = self.ask(q.as_uri(), rc="7")
        self.assertEqual((r.returncode, r.stdout), (7, b""))
        self.assertEqual([p.name for p in self.box.iterdir()], ["q.txt"])

    def test_bad_name_never_reaches_ghost(self):
        q = self.box / "q.txt"
        q.write_text("q")
        self.refused(q.as_uri(), name="Bad Name")

    def test_wrong_arguments(self):
        self.assertEqual(subprocess.run([str(ENTRY)], capture_output=True).returncode, 1)


if __name__ == "__main__":
    unittest.main()
