"""A result says which engine version made it. When the words a model is given change, that version has to change too, or
readings made before and after cannot be told apart. The tool schema was rewritten on 22 and 23 December 2026 (f23129a,
099ac5b), and results from before and after both say comprehension-v1 and 0.1.0.
"""

import hashlib
import json
import tomllib
from pathlib import Path

from humour_engine import __version__
from humour_engine.analysis.prompt import build_user_message, candidate_tool_schema, critique_tool_schema
from humour_engine.concept import prompt_hashes
from humour_engine.taxonomy import load_cards, load_taxonomy

ROOT = Path(__file__).resolve().parents[2]

# Engine version -> what a model is told: the published system prompts, both tool schemas, and the message around the
# material with the ontology and every pattern card. To change the words, raise the version in src/humour_engine/__init__.py
# and pyproject.toml, and add a line. Never rewrite an old one. Two versions may share a digest: a change to code alone, or
# an old wording put back.
TOLD = {
    "0.2.0": "04b1900a0dd815ca",
}


def test_a_change_to_what_the_model_is_told_changes_the_engine_version():
    message = build_user_message({"text": "a line"}, load_taxonomy(), list(load_cards()))
    told = json.dumps([sorted(prompt_hashes()), candidate_tool_schema(), critique_tool_schema(), message], sort_keys=True)
    digest = hashlib.sha256(told.encode()).hexdigest()[:16]
    assert TOLD.get(__version__) == digest, (
        f"what the model is told has changed: raise the engine version and add its line here with {digest!r}")
    assert list(TOLD)[-1] == __version__, "the current version is the last line"


def test_the_package_carries_the_same_version():
    assert tomllib.loads((ROOT / "pyproject.toml").read_text())["project"]["version"] == __version__
