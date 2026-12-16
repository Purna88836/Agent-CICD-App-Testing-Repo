"""Resolve enabled catalog agents and hand Copilot CLI only supported profile fields."""
import fnmatch
import os
import pathlib
import re
import subprocess
import sys
import yaml

ROOT = pathlib.Path(os.environ.get("GITHUB_WORKSPACE", ".")).resolve()
profile = yaml.safe_load((ROOT / "config/ai-agents-profile.yaml").read_text())
def safe_name(value):
    if not isinstance(value, str) or not re.fullmatch(r"[a-z0-9][a-z0-9-]{0,63}", value):
        raise ValueError("Invalid catalog agent ID.")
    return value
def match(name, globs):
    return any(fnmatch.fnmatchcase(name, x) for x in globs)
def output(k, v):
    with open(os.environ["GITHUB_OUTPUT"], "a") as out:
        print(f"{k}={v}", file=out)
def frontmatter(path):
    mark, yaml_text, body = path.read_text().split("---", 2)
    if mark.strip():
        raise ValueError("Expected starting YAML frontmatter.")
    return yaml.safe_load(yaml_text), body.lstrip()
def prepare(phase, candidate, event, branch, changed):
    agents = profile["agents"][phase]
    selected = []
    target = candidate / ".github/agents"
    target.mkdir(parents=True, exist_ok=True)
    for entry in agents:
        if not entry.get("enabled"):
            continue
        name = safe_name(entry["id"])
        metadata, body = frontmatter(ROOT / "catalog/agents" / f"{name}.agent.md")
        if name != metadata["name"] or not metadata["strict-tools-list"]:
            raise ValueError("Invalid name or unrestricted profile tools.")
        t = metadata["triggers"]
        paths = t["paths"]
        if phase not in metadata["phases"] or event not in t["events"] or not match(branch, t["branches"]["include"]):
            continue
        if not any(match(p, paths["include"]) and not match(p, paths.get("exclude", [])) for p in changed):
            continue
        standard = {k:metadata[k] for k in ("name","description","tools","strict-tools-list")}
        dest = target / f"{name}.agent.md"
        if dest.is_symlink():
            raise ValueError("Unexpected agent file symlink.")
        dest.write_text("---\n" + yaml.safe_dump(standard, sort_keys=False) + "---\n\n" + body)
        selected.append(name)
    if not selected or len(selected) != len(set(selected)):
        raise ValueError(f"No eligible distinct agents for {phase}.")
    return selected

mode = sys.argv[1]
if mode == "catalog":
    c = profile["catalog"]
    if c["repository"] != "Purna88836/Agent-CICD-Catalog" or not re.fullmatch("[a-f0-9]{40}", c["ref"]):
        raise SystemExit("Catalog must be the demo repo at a pinned commit.")
    output("ref", c["ref"])
    ids = set(profile["escalation"]["code_review"]["humans"])
    reviewers = [u["github_username"] for u in profile["humans"] if u["id"] in ids]
    if not reviewers or any(not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9-]{0,38}", r) for r in reviewers):
        raise SystemExit("The profile must define at least one valid reviewer.")
    output("reviewers", ",".join(reviewers))
else:
    phase, candidate, event, branch, paths = sys.argv[2:]
    rev = subprocess.check_output(["git","-C",str(ROOT/"catalog"),"rev-parse","HEAD"], text=True).strip()
    if rev != profile["catalog"]["ref"]:
        raise SystemExit("Catalog checkout does not match the profile.")
    selected = prepare(phase, pathlib.Path(candidate), event, branch, pathlib.Path(paths).read_text().splitlines())
    output("agents", ",".join(selected))
