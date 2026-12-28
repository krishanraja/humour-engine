"""The fleet wiring: auto-merge picks only our own ready pull request, and the closeout fold runs the harness hook.

A session note the fold cannot place is refused here, before the merge. Twice such a note was found only on main."""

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
HOOK = ROOT / ".claude" / "hooks" / "harness-closeout.mjs"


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
    actual = hashlib.sha256(HOOK.read_bytes()).hexdigest()
    assert pinned == actual


needs_node = pytest.mark.skipif(
    shutil.which("node") is None and not os.environ.get("CI"), reason="node is not installed")


def _fold(folder, notes):
    """Run the filing job's own shell step in a scratch clone whose main holds NOW.md, the hook and these notes.

    Returns its exit code, what it said, the notes left on that main and the NOW.md it holds afterwards.
    """
    step = yaml.safe_load((WORKFLOWS / "now-cap.yml").read_text())["jobs"]["fold"]["steps"][-1]["run"]
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    env |= {"GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1"}
    work = folder / "work"

    def git(*args):
        ran = subprocess.run(["git", "-c", "user.name=test", "-c", "user.email=test@example.com", *args],
                             cwd=work, env=env, check=True, capture_output=True)
        return ran.stdout.decode("utf-8")

    files = {"NOW.md": (ROOT / "NOW.md").read_bytes(), str(HOOK.relative_to(ROOT)): HOOK.read_bytes()}
    files |= {f"now-notes/{name}": body for name, body in notes.items()}
    for name, body in files.items():
        (work / name).parent.mkdir(parents=True, exist_ok=True)
        (work / name).write_bytes(body)
    git("init", "--quiet", "--bare", "--initial-branch=main", str(folder / "origin.git"))
    git("init", "--quiet", "--initial-branch=main")
    git("remote", "add", "origin", str(folder / "origin.git"))
    git("add", "--all", "--force")
    git("commit", "--quiet", "--message=start")
    git("push", "--quiet", "origin", "main")
    ran = subprocess.run(["bash", "-e", "-c", step], cwd=work, env=env, capture_output=True, text=True)
    git("fetch", "--quiet", "origin", "main")
    left = git("ls-tree", "--name-only", "origin/main", "now-notes/").split()
    return ran.returncode, ran.stdout + ran.stderr, left, git("show", "origin/main:NOW.md")


@needs_node
def test_the_fold_can_place_every_session_note_that_waits(tmp_path):
    # A red run here names the note to repair. If that note is already on main, every pull request is red until then.
    notes = {p.name: p.read_bytes() for p in (ROOT / "now-notes").glob("*.md")}
    code, said, left, _ = _fold(tmp_path, notes)
    assert (code, left) == (0, []), said


@needs_node
def test_the_fold_places_the_notes_that_once_turned_main_red(tmp_path):
    # Shortened. The North Star lines are word for word, and each was refused for the reason after "holds."
    # The title on the second is added here: notes in other repositories were refused for having one.
    set_today = "Set today by Krish; not measured until the bounded live run and its human evaluation run."
    not_accuracy = "This moves whether callers can use a reading, not the judged accuracy."
    red = {
        "2026-11-24-fleet-onboarding.md":
            "Status: humour-engine joins the fleet, with its checks and its North Star.\n"
            "Next: approve and run the bounded live run.\n"
            f"North Star check (2026-11-24): holds. {set_today}\n",
        "2026-12-23-missing-context-meaning.md":
            "# What missing_context is for\n\n"
            "Status: A caller can tell a line that works from one that needs explaining again.\n"
            "Next: a judge who did not build the engine fills in the packet.\n"
            f"North Star check (2026-12-23): holds. {not_accuracy}\n",
    }
    code, said, left, now = _fold(tmp_path, {name: text.encode() for name, text in red.items()})
    assert (code, left) == (0, []), said
    assert f"with its checks and its North Star. On the North Star: {set_today} (2026-11-24)" in now
    assert f"one that needs explaining again. On the North Star: {not_accuracy} (2026-12-23)" in now
    assert "What missing_context is for" not in now
    assert re.findall(r"^- Next.*$", now, re.M) == [
        "- Next (2026-12-23): a judge who did not build the engine fills in the packet."]
    assert re.findall(r"^- North Star check .*$", now, re.M) == ["- North Star check (2026-12-23): holds."]


@needs_node
@pytest.mark.parametrize("bad, why", [
    ("A paragraph with no label.\n\nNorth Star check (2026-12-23): holds.", "cannot place"),
    ("North Star check (2026-12-23): on track.", "needs one line"),
    ("North Star check (2026-12-23): holds. The target needs a recalibration.", "mentions a recalibration"),
])
def test_the_fold_refuses_a_note_it_cannot_place(tmp_path, bad, why):
    note = f"Status: The reading of a line is unchanged by this work.\nNext: judge the packet.\n\n{bad}\n"
    code, said, left, now = _fold(tmp_path, {"2026-12-23-bad.md": note.encode()})
    assert code != 0 and why in said, said
    assert left == ["now-notes/2026-12-23-bad.md"]
    assert now == (ROOT / "NOW.md").read_text(encoding="utf-8")
