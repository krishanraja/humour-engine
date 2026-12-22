# Picks the one pull request auto-merge.yml may merge, from
# `gh pr list --json number,headRefOid,isDraft,isCrossRepository,author,headRepositoryOwner,labels`.
# A pull request merges itself only when it is ready (not a draft), its head is
# exactly the commit CI passed, its branch lives in this repository (never a
# fork), its author is Krish or the Actions bot, and it carries no `keep` label
# in any letter case. A pull request whose label list is missing is held too:
# the list is always sent, empty when there are no labels, so its absence means
# nobody asked for it. Anything else is left for a person. Arguments: --arg sha <head sha> --arg owner <repository owner>.
# Tested in control-center by tests/api/autoMergeGuard.test.ts; tests/unit/test_fleet_wiring.py here.
def allowed_author: (.author.login // "") as $a
  | ($a == "krishanraja" or $a == "github-actions" or $a == "app/github-actions" or $a == "github-actions[bot]");
def kept: ((.labels | type) != "array") or any(.labels[]; (.name // "" | ascii_downcase) == "keep");
[ .[]
  | select(.isDraft | not)
  | select(.headRefOid == $sha)
  | select(.isCrossRepository == false)
  | select((.headRepositoryOwner.login // "") == $owner)
  | select(allowed_author)
  | select(kept | not)
][0].number // empty
