import pathlib, re, shutil, sys, os, yaml
profile = yaml.safe_load(pathlib.Path("config/ai-agents-profile.yaml").read_text())
phase = sys.argv[1]
agents = [a["id"] for a in profile["agents"][phase] if a.get("enabled")]
required = {"pre_deploy": {"requirements","pr-review","unit-testing"}, "post_deploy":{"deployment-validation"}}[phase]
if not required.issubset(agents) or len(agents) != len(set(agents)):
    raise SystemExit("Enable the required distinct agents in the profile.")
reviewer_ids = set(profile["escalation"]["requirement_clarification"]["humans"])
reviewers = [h["github_username"] for h in profile["humans"] if h["id"] in reviewer_ids]
if not reviewers or any(not re.fullmatch(r"[A-Za-z0-9-]{1,39}", u) for u in reviewers):
    raise SystemExit("Invalid reviewers in profile.")
cat = os.environ.get("CHECKOUT_CATALOG_SHA")
if cat != profile["catalog"]["ref"]:
    raise SystemExit("Catalog commit does not match the project profile.")
dest = pathlib.Path(".github/agents")
dest.mkdir(parents=True, exist_ok=True)
for agent in agents:
    if not re.fullmatch("[a-z0-9-]+", agent):
        raise SystemExit("Invalid agent ID.")
    shutil.copyfile(pathlib.Path("catalog/agents") / f"{agent}.agent.md", dest / f"{agent}.agent.md")
with open(os.environ["GITHUB_OUTPUT"], "a") as out:
    print(f"reviewers={','.join(reviewers)}", file=out)
with open(os.environ["GITHUB_STEP_SUMMARY"], "a") as out:
    print(f"### {phase.replace('_', ' ').title()} agents",file=out)
    for agent in agents:
        print(f"- `{agent}`",file=out)
