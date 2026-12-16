# Agentic CI/CD: four-job demo

One workflow, four jobs in the same run:
1. **Pre-deploy agents:** load the project profile, pin the public synthetic agent catalog, run Task Compliance, run the Pytest agent and real pytest, then let Copilot use the local MCP tools to publish a draft PR. If requirements are missing, the agent asks on the issue. The run ends as waiting; only the repo owner's `/resume <answer>` starts a new run. The new run repeats the checks.
2. **DEV human approval:** references the native GitHub `dev` environment. Missing Required reviewers blocks the sequence; the deploy job also checks GitHub's approval history for this run.
3. **Build and deploy:** echoes build and DEV deployment statements. No AWS or other real infrastructure is touched.
4. **Documentation agent:** writes Markdown from the actual run evidence into the Actions summary and an artifact.

## Setup you control
- **Settings → Environments → dev:** add at least one **Required reviewer**. If you will approve a run you started, leave Prevent self-review off or use a second person to approve. On GitHub Free, Pro and Team, required reviewers are only supported for public repositories. This app repo remains private unless you decide otherwise. Without a native reviewer rule, no deploy is allowed.
- GitHub Actions uses Copilot CLI v1.0.128 and Node 22. If the default `GITHUB_TOKEN` Copilot authorization is denied, fix Copilot access or use a personal fine-grained Copilot Requests token in the Actions secret named `DEMO_COPILOT_TOKEN`. Do not use client credentials. No fixture or simulated AI responses are used.
- This repo already has the Actions setting that allows Actions to create draft PRs. The tool does not approve or merge. The configured PR reviewer needs access to this repository. Repo visibility, reviewers on DEV, and Copilot billing are not changed by the workflow.

## Start a new demo
1. Create an issue: “Cap the order discount. Accept discounts at the approved maximum and reject anything above. Ask the owner for the percentage.”
2. Branch from the current main as `feature/issue-N` using the issue number. In `src/discount.py`, set the synthetic cap to 25%. Add a pytest check for 25% allowed and 26% rejected (or let the Pytest agent propose it). Push the branch as owner, or run **Agentic CI/CD** from main with the issue number. Use a fresh issue and branch: old rehearsal branches contain the previous Node demo.
3. Reply on that issue: `/resume Set the maximum to 25%; reject 26% and higher.` Copilot handles GitHub calls through the local MCP server.
4. Show the agent-created draft and real tests. Then use **Review deployments → dev → Approve and deploy** in the same Actions run that produced the draft. The deployment is echo-only. Show the documentation in **Summary**.

## Source map
- `config/ai-agents-profile.yaml`: agents selected per phase and humans.
- Public `Agent-CICD-Catalog`: each agent's Markdown, tools, phases, use cases, event/branch/path triggers.
- `mcp/agent_cicd_mcp.py`: official Python SDK FastMCP server, started by Copilot as a local stdio process. This is not a web service and needs no exposed port.
- `config/agent-cicd.mcp.json`: Python command, args and environment variable references (no secrets committed).
- `src/`, `tests/`: standalone Python discount example. If the Pytest agent proposes edits, the workflow tests them and uploads a patch; only the developer decides whether to apply them to the PR. The committed revision has to pass on its own.
