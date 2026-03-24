from runner.blueprints.nuget_upgrade import build_nuget_upgrade_blueprint


def test_nuget_blueprint_validation_steps():
    bp = build_nuget_upgrade_blueprint()
    names = [f.__name__ for f in bp.validation_steps]
    assert names == ["validate_build", "validate_test"]
