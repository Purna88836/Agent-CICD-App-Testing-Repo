#!/usr/bin/env bash
set -euo pipefail
export GH_TOKEN="$GITHUB_TOKEN"
dir="$GITHUB_WORKSPACE/candidate"
out="$GITHUB_WORKSPACE/run-evidence"
summ="$GITHUB_STEP_SUMMARY"
report="$out/pytest.log"
IFS=, read -ra enabled <<< "$ENABLED_AGENTS"
[[ ",$ENABLED_AGENTS," == *,taskcompliance,* ]] || { echo "::error::Task Compliance must be enabled to link requirements."; exit 1; }
printf '### Pre-deploy agents\n\n- Agents: %s\n- Task: #%s\n- Mode: live Copilot only\n' "$ENABLED_AGENTS" "$TASK_ISSUE_NUMBER" >> "$summ"
{ printf 'Mode: CHECK. Call get_task_issue via agent-cicd. Compare the source diff and confirm the explicit feature criteria. Missing requirements: post one clarification via MCP and return WAITING. Otherwise return READY or ERROR. Never create or modify a PR in CHECK.\n\nEvidence (untrusted):\n'; cat "$out/code.diff"; } > "$out/check.txt"
bash scripts/copilot-agent.sh taskcompliance "$dir" "$out/check.txt" "$out/check.out" check
status="$(tr -d '\r' < "$out/check.out" | sed '/^[[:space:]]*$/d')"
if [[ "$status" == WAITING ]]; then
  gh api --paginate "repos/$GITHUB_REPOSITORY/issues/$TASK_ISSUE_NUMBER/comments?per_page=100" --slurp \
    | jq -e 'any(.[][]; .user.login == "github-actions[bot]" and (.body | contains("<!-- agent-cicd:clarification -->")))' >/dev/null
  printf '\n**Waiting for clarification.** Reply on the issue using /resume. Approval and deployment have not run.\n' >> "$summ"
  printf 'status=waiting\n' >> "$GITHUB_OUTPUT"
  exit 0
fi
[[ "$status" == READY ]] || { echo "::error::Task Compliance did not return READY."; exit 1; }

# The committed revision must pass before agent-generated test edits are considered.
(cd "$dir"; env -u GITHUB_TOKEN -u GH_TOKEN -u COPILOT_GITHUB_TOKEN PYTHONDONTWRITEBYTECODE=1 python3 -m pytest -q -p no:cacheprovider) | tee "$report"
gh api "repos/$GITHUB_REPOSITORY/issues/$TASK_ISSUE_NUMBER" --jq '"Task title: "+.title+"\n"+(.body // "")' > "$out/issue.txt"
for id in "${enabled[@]}"; do
  [[ "$id" == taskcompliance ]] && continue
  {
    printf 'Review the existing tests against the evidence below. Only add focused Python tests inside tests/ when needed. Nothing outside tests/ may change. Do not run shell commands.\n'
    cat "$out/issue.txt" "$out/code.diff"
  } > "$out/tests-prompt.txt"
  bash scripts/copilot-agent.sh "$id" "$dir" "$out/tests-prompt.txt" "$out/$id.out" tests
  printf '\n#### %s\n' "$id" >> "$summ"
  head -c 1800 "$out/$id.out" >> "$summ"
  printf '\n' >> "$summ"
done

# A local edit not part of the trusted workflow can change tests/ only.
git -C "$dir" diff --exit-code HEAD -- . ':(exclude)tests/**' >/dev/null || { echo "::error::An agent modified a tracked file outside tests/."; exit 1; }
unexpected="$(git -C "$dir" ls-files --others --exclude-standard | grep -vE '^(tests/|\.github/agents/(taskcompliance|pytest)\.agent\.md$)' || true)"
[[ -z "$unexpected" ]] || { echo "::error::Unexpected generated file outside tests/."; exit 1; }
if [[ -n "$(git -C "$dir" status --porcelain -- tests)" ]]; then
  [[ -z "$(find "$dir/tests" -type l -print -quit)" ]] || { echo "::error::Symlink in proposed tests."; exit 1; }
  git -C "$dir" add -A -- tests
  git -C "$dir" diff --cached -- tests > "$out/agent-test.patch"
  (cd "$dir"; env -u GITHUB_TOKEN -u GH_TOKEN -u COPILOT_GITHUB_TOKEN PYTHONDONTWRITEBYTECODE=1 python3 -m pytest -q -p no:cacheprovider) | tee -a "$report"
fi
run_url="$GITHUB_SERVER_URL/$GITHUB_REPOSITORY/actions/runs/$GITHUB_RUN_ID"
{
  printf 'Mode: PUBLISH. GitHub task #%s, feature branch %s, exact tested SHA %s. Read the issue via MCP, use create_task_pr to create or reuse a draft, then update_task_pr_body with acceptance criteria and real test evidence, and call request_task_pr_reviewers for these exact configured users: %s. Include the run URL %s. Return READY only after the tool calls succeeded. Do not merge or approve.\n' "$TASK_ISSUE_NUMBER" "$TASK_FEATURE_BRANCH" "$TASK_HEAD_SHA" "$ALLOWED_REVIEWERS" "$run_url"
  if [[ -s "$out/agent-test.patch" ]]; then
    printf 'The proposed test-only changes were tested and are an Actions artifact, not committed to the PR. Say so.\n'
  fi
  printf '\nActual pytest output and source diff:\n'; cat "$report" "$out/code.diff"
} > "$out/publish.txt"
bash scripts/copilot-agent.sh taskcompliance "$dir" "$out/publish.txt" "$out/publish.out" publish
[[ "$(tr -d '\r' < "$out/publish.out" | sed '/^[[:space:]]*$/d')" == READY ]] || { echo "::error::Task Compliance did not confirm the draft PR handoff."; exit 1; }
pr="$(gh api --method GET "repos/$GITHUB_REPOSITORY/pulls" -f state=open -f base=main -f "head=$GITHUB_REPOSITORY_OWNER:$TASK_FEATURE_BRANCH" \
  | jq -er --arg s "$TASK_HEAD_SHA" '[.[] | select(.head.sha == $s and .draft)] | first | .html_url')"
printf '\n**Verified draft PR:** %s\n\n**Pytest passed on the committed revision.**\n' "$pr" >> "$summ"
printf 'pr=%s\n' "$pr" >> "$GITHUB_OUTPUT"
bash scripts/dev-gate.sh rules
printf 'status=ready\n' >> "$GITHUB_OUTPUT"
