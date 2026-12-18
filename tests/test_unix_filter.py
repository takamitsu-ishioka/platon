"""Tests for scripts/platon_unix_filter.sh with a fake Ghost (no network, no LLM)."""
import os
import subprocess
import tempfile
import unittest
from pathlib import Path

FILTER = Path(__file__).resolve().parents[1] / "scripts" / "platon_unix_filter.sh"
FAKE = '#!/bin/bash\nprintf "%s\\n" "$@"\ncat\necho "ghost message" >&2\nexit "${FAKE_RC:-0}"\n'


class UnixFilterTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.ghost = Path(self.tmp.name) / "ghost_ask.sh"
        self.ghost.write_text(FAKE)
        self.ghost.chmod(0o755)

    def ask(self, name, text="", rc="0", args=None):
        argv = [str(FILTER), name, str(self.ghost), "target dir", "sonnet", "persona"] if args is None else [str(FILTER), *args]
        return subprocess.run(argv, input=text.encode(), capture_output=True, env={**os.environ, "FAKE_RC": rc})

    def test_question_passes_through_unchanged(self):
        text = "1 行目\n\n  $(id) `id` \"'\\ 最後に改行なし"
        r = self.ask("yamada", text)
        self.assertEqual(r.returncode, 0)
        self.assertEqual(r.stdout.decode(), "ext-yamada\ntarget dir\nsonnet\npersona\n" + text)
        self.assertEqual(r.stderr.decode(), "ghost message\n")

    def test_every_caller_is_marked_as_external(self):
        for name in ("yamada", "ext-yamada"):
            self.assertTrue(self.ask(name).stdout.startswith(f"ext-{name}\n".encode()))

    def test_exit_code_of_ghost_is_returned(self):
        self.assertEqual(self.ask("yamada", "q", "7").returncode, 7)

    def test_bad_input_never_reaches_ghost(self):
        for name in ("", "Yamada", "../x", "a b", "-a", "a" * 33, "a\nb"):
            r = self.ask(name, "q")
            self.assertEqual((r.returncode, r.stdout), (1, b""), name)
        self.assertEqual(self.ask("", args=[]).returncode, 1)
        self.assertEqual(self.ask("", args=["a", "/nonexistent", "t", "m", "p"]).returncode, 1)


ENTRY = Path(__file__).resolve().parents[1] / "lan" / "bin" / "platon_lan_entry.sh"


class LanEntryTest(UnixFilterTest):
    def entry(self, expires="2999-12-31", text=None, ssh=None, asker="yamada"):
        env = {k: v for k, v in os.environ.items() if k not in ("SSH_ORIGINAL_COMMAND", "GHOST_ASKER")}
        env["GHOST_ASKER"] = asker
        if ssh is not None:
            env["SSH_ORIGINAL_COMMAND"] = ssh
        argv = [str(ENTRY), str(self.ghost), "target", "sonnet", "persona", expires]
        return subprocess.run(argv, input=None if text is None else text.encode(), capture_output=True, env=env,
                              stdin=subprocess.DEVNULL if text is None else None)

    def test_ssh_command_goes_through_the_filter(self):
        q = "1 行目\n  $(id) `id` \"'"
        r = self.entry(ssh=q)
        self.assertEqual(r.returncode, 0)
        self.assertEqual(r.stdout.decode(), "ext-yamada\ntarget\nsonnet\npersona\n" + q + "\n")

    def test_stdin_goes_through_the_filter(self):
        self.assertEqual(self.entry(text="piped").stdout.decode(), "ext-yamada\ntarget\nsonnet\npersona\npiped")

    def test_refused_after_expiry_or_without_a_valid_name(self):
        for r in (self.entry("2000-01-01", text="q"), self.entry(text="q", asker="Bad Name"), self.entry(text="q", asker="")):
            self.assertEqual((r.returncode, r.stdout), (1, b""))


if __name__ == "__main__":
    unittest.main()
