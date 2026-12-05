"""Distinct sessions stay distinct (#2).

Without nodus-state installed, `entry.py` used to define a stand-in
`SessionKey` whose `to_string()` returned only `agent_id`. The store keys
entries by that string, so every user of an agent shared one transcript. The
existing suite never ran without nodus-state, so it could not see this.
"""
import pathlib
import re
import subprocess
import sys
import textwrap

import pytest

from nodus_session import InMemorySessionStore, SessionKey, SessionManager

ROOT = pathlib.Path(__file__).resolve().parent.parent


@pytest.mark.parametrize(
    "a, b",
    [
        (SessionKey("main", channel="slack", peer="U1"), SessionKey("main", channel="slack", peer="U2")),
        (SessionKey("main", channel="slack", thread="T1"), SessionKey("main", channel="slack", thread="T2")),
        (SessionKey("main", channel="slack", peer="U1"), SessionKey("main", channel="discord", peer="U1")),
        (SessionKey("main"), SessionKey("main", channel="slack", peer="U1")),
    ],
)
def test_two_keys_are_two_sessions(a, b):
    store = InMemorySessionStore()
    manager = SessionManager(store)
    manager.append_message(a, {"role": "user", "content": "from a"})
    manager.append_message(b, {"role": "user", "content": "from b"})
    assert len(store) == 2
    assert [m["content"] for m in store.load(b).messages] == ["from b"]


# closes: #2
def test_without_nodus_state_the_import_fails_instead_of_sharing_sessions():
    """Hide nodus_state from the import system and import nodus_session.

    Against the unfixed package this import succeeded with the stand-in, and
    two peers then read one transcript. Now it fails, naming the module.
    """
    script = textwrap.dedent(
        """
        import sys

        class _Hide:
            def find_spec(self, name, path=None, target=None):
                if name == "nodus_state" or name.startswith("nodus_state."):
                    raise ModuleNotFoundError(f"No module named {name!r}", name=name)
                return None

        sys.meta_path.insert(0, _Hide())
        try:
            import nodus_session
        except ImportError as exc:
            print("REFUSED", exc.name)
        else:
            m = nodus_session.SessionManager(nodus_session.InMemorySessionStore())
            K = nodus_session.SessionKey
            m.append_message(K("a", channel="slack", peer="U1"), {"role": "user", "content": "U1"})
            seen = m.get_or_create(K("a", channel="slack", peer="U2")).messages
            print("IMPORTED; U2 sees", [x["content"] for x in seen])
        """
    )
    out = subprocess.run(
        [sys.executable, "-c", script], cwd=ROOT, capture_output=True, text=True, timeout=60,
    )
    assert out.stdout.strip() == "REFUSED nodus_state", out.stdout + out.stderr


# closes: #2
def test_nodus_state_is_a_required_dependency():
    text = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
    block = re.search(r"^dependencies = \[(.*?)\]", text, re.MULTILINE | re.DOTALL)
    assert block, "pyproject.toml has no top-level dependencies list"
    assert any(d.startswith("nodus-state") for d in re.findall(r'"([^"]+)"', block.group(1)))
