#!/usr/bin/env bash
set -euo pipefail
if ! gh api "repos/$GITHUB_REPOSITORY/environments/dev" \
   --jq '.protection_rules | any(.type == "required_reviewers" and (.reviewers | length > 0))' | grep -qx true; then
  echo '::error::DEV is missing native required reviewers, or the workflow cannot verify them. No deploy.'
  exit 1
fi
if [[ "${1:-rules}" == approved ]]; then
  if ! gh api "repos/$GITHUB_REPOSITORY/actions/runs/$GITHUB_RUN_ID/approvals" \
    --jq 'any(.[]; .state == "approved" and any(.environments[]; (.name | ascii_downcase) == "dev"))' | grep -qx true; then
    echo '::error::No native DEV approval was found for this workflow run. No deploy.'
    exit 1
  fi
fi
