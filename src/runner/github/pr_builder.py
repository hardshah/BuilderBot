def build_pr_from_run_log(run_log) -> tuple[str, str]:
    title = "chore: nuget-upgrade dependencies"
    packages = "\n".join(
        f"- {p.get('name')}: {p.get('from_version')} -> {p.get('to_version')}"
        for p in run_log.upgraded_packages
    ) or "- None"
    fixes = "\n".join(
        f"- {f.get('file')}: {f.get('summary')}"
        for f in run_log.applied_fixes
    ) or "- None"
    body = (
        "## Summary\nAutomated NuGet package upgrades.\n\n"
        "## Upgraded Packages\n" + packages + "\n\n"
        "## Compatibility Fixes Applied\n" + fixes + "\n\n"
        "## Validation\n- build/test results\n"
    )
    return title, body
