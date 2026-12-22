"""The fleet wiring: auto-merge picks only our own ready pull request, and the closeout fold runs the harness hook."""

import hashlib
import json
import os
import re
import shutil
import subprocess
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[2]
WORKFLOWS = ROOT / ".github" / "workflows"
PICK = ROOT / ".github" / "scripts" / "auto-merge-pick.jq"


def test_workflows_parse_and_auto_merge_follows_ci():
    names = {}
    for path in WORKFLOWS.glob("*.yml"):
        names[path.name] = yaml.safe_load(path.read_text())["name"]
    assert names["ci.yml"] == "CI"
    auto = yaml.safe_load((WORKFLOWS / "auto-merge.yml").read_text())
    assert auto[True]["workflow_run"]["workflows"] == ["CI"]  # yaml reads `on` as True


def _pick(prs, sha="abc", owner="krishanraja"):
    out = subprocess.run(
        ["jq", "-r", "--arg", "sha", sha, "--arg", "owner", owner, "-f", str(PICK)],
        input=json.dumps(prs), capture_output=True, text=True, check=True,
    )
    return out.stdout.strip()


def _pr(**over):
    pr = {"number": 7, "headRefOid": "abc", "isDraft": False, "isCrossRepository": False,
          "author": {"login": "krishanraja"}, "headRepositoryOwner": {"login": "krishanraja"}, "labels": []}
    pr.update(over)
    return pr


@pytest.mark.skipif(shutil.which("jq") is None, reason="jq is not installed")
def test_auto_merge_picks_only_our_ready_pull_request_at_the_green_sha():
    assert _pick([_pr()]) == "7"
    assert _pick([_pr(author={"login": "github-actions[bot]"})]) == "7"
    assert _pick([_pr(isDraft=True)]) == ""
    assert _pick([_pr(headRefOid="other")]) == ""
    assert _pick([_pr(isCrossRepository=True)]) == ""
    assert _pick([_pr(author={"login": "someone-else"})]) == ""
    assert _pick([_pr(headRepositoryOwner={"login": "someone-else"})]) == ""


@pytest.mark.skipif(shutil.which("jq") is None, reason="jq is not installed")
def test_auto_merge_leaves_a_pull_request_labelled_keep_for_krish():
    for name in ("keep", "Keep", "KEEP"):
        assert _pick([_pr(labels=[{"name": "bug"}, {"name": name}])]) == ""
    assert _pick([_pr(labels=[{"name": "bug"}, {"name": "keep-warm"}])]) == "7"
    # The list is always sent, so a missing one means nobody asked for it: hold.
    unasked = _pr()
    del unasked["labels"]
    assert _pick([unasked]) == ""
    assert _pick([_pr(labels=None)]) == ""
    assert "headRepositoryOwner,labels)" in (WORKFLOWS / "auto-merge.yml").read_text()


def _merge_step(tmp_path, *looks):
    """Run the workflow's own merge step, its real shell and jq, against a stand-in gh.

    Each look is the label list one read of the pull request returns, in order; the last one repeats.
    """
    step = yaml.safe_load((WORKFLOWS / "auto-merge.yml").read_text())["jobs"]["merge"]["steps"][-1]["run"]
    tmp_path.mkdir()
    for n, labels in enumerate(looks, 1):
        (tmp_path / f"prs{n}.json").write_text(json.dumps([_pr(labels=labels)]))
    runs = {"workflow_runs": [{"name": "CI", "status": "completed", "conclusion": "success"}]}
    (tmp_path / "runs.json").write_text(json.dumps(runs))
    gh = tmp_path / "gh"
    gh.write_text(f"""#!/bin/sh
echo "$*" >> "{tmp_path}/calls"
case "$1 $2" in
  "pr list") n=$(grep -c '^pr list' "{tmp_path}/calls"); [ -f "{tmp_path}/prs$n.json" ] || n={len(looks)}
    cat "{tmp_path}/prs$n.json" ;;
  "api "*) q=.; while [ $# -gt 0 ]; do [ "$1" = --jq ] && q=$2; shift; done; jq -r "$q" "{tmp_path}/runs.json" ;;
esac
""")
    gh.chmod(0o755)
    env = {**os.environ, "PATH": f"{tmp_path}{os.pathsep}{os.environ['PATH']}", "GH_TOKEN": "none",
           "REPO": "krishanraja/repo", "SHA": "abc", "BRANCH": "claude/x", "OWNER": "krishanraja"}
    subprocess.run(["bash", "-e", "-c", step], cwd=ROOT, env=env, check=True, capture_output=True, text=True)
    return "pr merge 7 " in (tmp_path / "calls").read_text()


@pytest.mark.skipif(shutil.which("jq") is None, reason="jq is not installed")
def test_the_merge_step_reads_the_label_and_looks_again_before_merging(tmp_path):
    assert _merge_step(tmp_path / "none", []) is True
    assert _merge_step(tmp_path / "other", [{"name": "bug"}]) is True
    assert _merge_step(tmp_path / "kept", [{"name": "keep"}]) is False
    assert _merge_step(tmp_path / "late", [], [{"name": "Keep"}]) is False  # added after the first look


def test_closeout_fold_pins_the_harness_hook():
    pinned = re.search(r'echo "([0-9a-f]{64})  \.claude/hooks/harness-closeout\.mjs"',
                       (WORKFLOWS / "now-cap.yml").read_text()).group(1)
    actual = hashlib.sha256((ROOT / ".claude" / "hooks" / "harness-closeout.mjs").read_bytes()).hexdigest()
    assert pinned == actual
