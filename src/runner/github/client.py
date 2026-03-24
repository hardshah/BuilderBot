from __future__ import annotations

class GitHubService:
    def __init__(self, token: str) -> None:
        from github import Github

        self.client = Github(token)

    @staticmethod
    def parse_repo_url(url: str) -> tuple[str, str]:
        parts = url.rstrip("/").split("/")
        owner, repo = parts[-2], parts[-1]
        if repo.endswith(".git"):
            repo = repo[:-4]
        return owner, repo

    def create_pull_request(self, owner: str, repo: str, branch: str, title: str, body: str) -> str:
        repo_obj = self.client.get_repo(f"{owner}/{repo}")
        pr = repo_obj.create_pull(title=title, body=body, head=branch, base=repo_obj.default_branch)
        return pr.html_url


def commit_and_push(sandbox, branch: str, run_log) -> str:
    sandbox.run_command(f"git checkout -B {branch}")
    sandbox.run_command("git add -A")
    sandbox.run_command('git commit -m "chore: nuget-upgrade dependencies"')
    sandbox.run_command(f"git push -u origin {branch}")
    return branch
