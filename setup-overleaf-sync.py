#!/usr/bin/env python3
"""
Simplified Overleaf sync setup for GitHub repositories.
Adds GitHub Action workflow for bidirectional sync with Overleaf.
"""

import os
import sys
import shutil
import subprocess
import argparse
from pathlib import Path

# The Overleaf Git token lives OUTSIDE this repo. Never copy it into a repo.
# Default: ~/.mcp-auth/overleaf/git-token (synced across Macs via Box/unison).
# Override with the OVERLEAF_TOKEN_FILE environment variable.
TOKEN_FILE = Path(os.environ.get(
    "OVERLEAF_TOKEN_FILE", Path.home() / ".mcp-auth" / "overleaf" / "git-token"
))


def set_secrets_with_gh(owner, repo_name, overleaf_id):
    """Set the repo's secrets with the gh CLI, piping values over stdin so
    the token never appears on a command line, in a file in the repo, or in
    output. Returns True if the token secret was set."""
    if shutil.which("gh") is None:
        return False
    full = f"{owner}/{repo_name}"
    if overleaf_id:
        subprocess.run(["gh", "secret", "set", "OVERLEAF_PROJECT_ID", "-R", full],
                       input=overleaf_id, text=True, capture_output=True)
        print(f"✓ Set OVERLEAF_PROJECT_ID on {full}")
    if not TOKEN_FILE.is_file():
        print(f"! No token file at {TOKEN_FILE}; set OVERLEAF_GIT_TOKEN manually (see below).")
        return False
    token = TOKEN_FILE.read_text().strip()
    r = subprocess.run(["gh", "secret", "set", "OVERLEAF_GIT_TOKEN", "-R", full],
                       input=token, text=True, capture_output=True)
    if r.returncode == 0:
        print(f"✓ Set OVERLEAF_GIT_TOKEN on {full} from {TOKEN_FILE}")
        return True
    print(f"! gh secret set failed: {r.stderr.strip()}")
    return False


def run_command(cmd, cwd=None, check=True):
    """Run a shell command and return the result."""
    result = subprocess.run(
        cmd,
        shell=True,
        cwd=cwd,
        capture_output=True,
        text=True,
        check=False
    )
    if check and result.returncode != 0:
        print(f"Error running command: {cmd}")
        print(f"stdout: {result.stdout}")
        print(f"stderr: {result.stderr}")
        sys.exit(1)
    return result


def main():
    parser = argparse.ArgumentParser(
        description="Set up Overleaf sync for a GitHub repository"
    )
    parser.add_argument(
        "repo_path",
        help="Path to the repository (can be relative or absolute)"
    )
    parser.add_argument(
        "--overleaf-id",
        help="Overleaf project ID (optional, for verification)"
    )
    parser.add_argument(
        "--commit",
        action="store_true",
        help="Automatically commit and push the workflow file"
    )

    args = parser.parse_args()

    # Get absolute path to repo
    repo_path = Path(args.repo_path).resolve()
    if not repo_path.exists():
        print(f"Error: Repository path does not exist: {repo_path}")
        sys.exit(1)

    # Check if it's a git repo
    if not (repo_path / ".git").exists():
        print(f"Error: {repo_path} is not a git repository")
        sys.exit(1)

    print(f"Setting up Overleaf sync for: {repo_path.name}")
    print()

    # Get script directory and workflow template
    script_dir = Path(__file__).parent
    workflow_template = script_dir / "overleaf-sync.yml"

    if not workflow_template.exists():
        print(f"Error: Workflow template not found at {workflow_template}")
        sys.exit(1)

    # Create .github/workflows directory
    workflows_dir = repo_path / ".github" / "workflows"
    workflows_dir.mkdir(parents=True, exist_ok=True)

    # Copy workflow file
    workflow_dest = workflows_dir / "overleaf-sync.yml"
    shutil.copy(workflow_template, workflow_dest)
    print(f"✓ Created workflow file: .github/workflows/overleaf-sync.yml")
    print()

    # Get GitHub repo info
    result = run_command(
        "git remote get-url origin",
        cwd=repo_path,
        check=False
    )

    if result.returncode == 0:
        origin_url = result.stdout.strip()
        # Parse owner/repo from URL
        if "github.com" in origin_url:
            # Handle both HTTPS and SSH URLs
            if origin_url.startswith("https://"):
                repo_path_part = origin_url.replace("https://github.com/", "").replace(".git", "")
            else:
                repo_path_part = origin_url.split(":")[-1].replace(".git", "")

            owner, repo_name = repo_path_part.split("/")
            secrets_url = f"https://github.com/{owner}/{repo_name}/settings/secrets/actions"

            token_set = set_secrets_with_gh(owner, repo_name, args.overleaf_id)
            print()
            print("=" * 70)
            print("NEXT STEPS - Set up GitHub Secrets" + (" (token already set)" if token_set else ""))
            print("=" * 70)
            print()
            print(f"1. Go to: {secrets_url}")
            print()
            print("2. Add two repository secrets:")
            print()
            print("   Secret 1: OVERLEAF_PROJECT_ID")
            print("   - Get this from your Overleaf project URL:")
            print("     https://www.overleaf.com/project/YOUR_PROJECT_ID_HERE")
            if args.overleaf_id:
                print(f"   - Value: {args.overleaf_id}")
            print()
            print("   Secret 2: OVERLEAF_GIT_TOKEN")
            print(f"   - Stored locally in: {TOKEN_FILE}  (never commit it)")
            print(f"   - Set it with: gh secret set OVERLEAF_GIT_TOKEN -R {owner}/{repo_name} < {TOKEN_FILE}")
            print("   - New token: https://www.overleaf.com/user/settings > Git Integration;")
            print(f"     write it to {TOKEN_FILE} (and the Box copy), then rerun this script")
            print()
            print("=" * 70)
            print()

    # Optionally commit and push
    if args.commit:
        print("Committing and pushing workflow file...")
        run_command("git add .github/workflows/overleaf-sync.yml", cwd=repo_path)
        run_command(
            'git commit -m "Add Overleaf sync GitHub Action workflow"',
            cwd=repo_path
        )
        run_command("git push", cwd=repo_path)
        print("✓ Pushed to GitHub")
        print()
    else:
        print("To commit and push the workflow:")
        print("  cd", repo_path)
        print("  git add .github/workflows/overleaf-sync.yml")
        print('  git commit -m "Add Overleaf sync workflow"')
        print("  git push")
        print()

    print("✓ Setup complete!")
    print()
    print("Once secrets are set, the workflow will:")
    print("  - Push your commits to Overleaf automatically")
    print("  - Pull from Overleaf every hour")
    print("  - Allow manual sync from Actions tab")


if __name__ == "__main__":
    main()
