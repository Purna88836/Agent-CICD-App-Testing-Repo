# Agentic CI/CD: Issue → PR → simulated DEV
This standalone demo contains only synthetic data. No Jira, client systems, AWS, paid checkout, or real deployment.

## Two repositories
- **Agent-CICD-Catalog:** public, synthetic reusable agent profiles.
- **Agent-CICD-App-Testing-Repo:** private consumer, with the app, real unit tests, [project profile](config/ai-agents-profile.yaml), and workflows. The workflows check out the exact catalog commit in the profile. When upgrading the catalog ref, update both workflows and the profile together.

## Before the demo
1. Under Settings → Actions → General → Workflow permissions, turn on **Allow GitHub Actions to create and approve pull requests** for this repo if not enabled. This workflow only creates draft PRs, never approves or merges. The write job is separate from the Copilot job.
2. Verify a run with the built-in token and `copilot-requests: write`. In a personal repo, usage is billed to the repo owner's Copilot seat. If the built-in auth is unavailable, set an authorized personal fine-grained Copilot Requests token as the repository Actions secret `DEMO_COPILOT_TOKEN`. Never paste it into an issue or chat. Copilot runs have time limits. Exact AI credits are not collected in this demo.
3. Optional fallback: **Run workflow → fixture** exercises the pipeline with labeled rehearsal responses (not AI). Tests are still real.

## Live sequence
1. Open the synthetic issue **Cap the order discount**. Its requirements deliberately omit the cap.
2. Push the prepared feature branch `feature/issue-N` as the repo owner, or run **Pre-deploy** from `main` with that issue number. The prepared sample diff sets a 25% cap and adds boundary tests. It is a developer-seeded change, not AI-generated code.
3. Show the GitHub Actions question on the issue. As the repo owner, comment: `/resume Cap the discount at 25%; reject 26% and above.` A fresh run reads it. No runner waits for a human reply.
4. Open the draft PR. Show the tests and agent review. Only after human review, mark ready and merge if you want to trigger the **Post-deploy** workflow. Copilot does not approve/merge.
5. Show the post-deploy run's **Summary**: tests, DEV echo, and validation agent summary. There is no real infrastructure deployment. The manual Post-deploy entry is for rehearsal.
6. Use the run summary as the status portal for tomorrow: selected agents, mode, gate/test result and PR link. GitHub Actions shows job duration. GitHub billing is the source for actual AI credit usage, not a value fabricated in the demo.

## Local tests
```sh
npm test
```
