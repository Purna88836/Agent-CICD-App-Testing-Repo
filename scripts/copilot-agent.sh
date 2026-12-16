#!/usr/bin/env bash
set -euo pipefail
agent="$1"; dir="$2"; prompt="$3"; result="$4"; mode="$5"
[[ "$agent" =~ ^[a-z0-9-]+$ && -s "$prompt" ]]
opts=(--agent="$agent" --no-ask-user --disable-builtin-mcps --disable-mcp-server computer-use --deny-tool=shell -s)
if [[ "$mode" == check || "$mode" == publish ]]; then
  opts+=(--deny-tool=write --additional-mcp-config="@$GITHUB_WORKSPACE/config/agent-cicd.mcp.json")
  if [[ "$mode" == check ]]; then
    opts+=(--allow-tool='agent-cicd(get_task_issue),agent-cicd(comment_on_task_issue)')
  else
    opts+=(--allow-tool='agent-cicd(get_task_issue),agent-cicd(create_task_pr),agent-cicd(update_task_pr_body),agent-cicd(request_task_pr_reviewers)')
  fi
elif [[ "$mode" == tests ]]; then
  opts+=(--allow-tool=write)
else
  opts+=(--deny-tool=write)
fi
(cd "$dir"; TASK_MODE="$mode" timeout 150s copilot "${opts[@]}" -p "$(head -c 14000 "$prompt")") > "$result"
test -s "$result"
