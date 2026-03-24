from runner.blueprints.base import Blueprint
from runner.blueprints.nuget_upgrade import build_nuget_upgrade_blueprint


def get_blueprint(name: str) -> Blueprint:
    if name == "nuget-upgrade":
        return build_nuget_upgrade_blueprint()
    raise ValueError(f"Unknown blueprint: {name}")


def list_blueprints() -> list[str]:
    return ["nuget-upgrade"]
