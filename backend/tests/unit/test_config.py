from pathlib import Path

import pytest
from pydantic import ValidationError

from visual_graph.config import Settings

ENV_VARS = (
    "APP_ENV",
    "API_PORT",
    "UPLOAD_DIR",
    "MAX_UPLOAD_MB",
    "RELATION_NEAR_THRESHOLD",
    "RELATION_IOU_THRESHOLD",
    "RELATION_DIRECTION_MARGIN",
    "RELATION_CONTAINMENT_THRESHOLD",
)


@pytest.fixture(autouse=True)
def clean_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    for name in ENV_VARS:
        monkeypatch.delenv(name, raising=False)


def make(**overrides: object) -> Settings:
    return Settings(_env_file=None, **overrides)  # type: ignore[arg-type]


def test_defaults_match_technical_report() -> None:
    settings = make()

    assert settings.app_env == "development"
    assert settings.relation_near_threshold == 0.18
    assert settings.relation_iou_threshold == 0.10
    assert settings.relation_direction_margin == 0.05
    assert settings.relation_containment_threshold == 0.90
    assert settings.upload_dir == Path("data/uploads")
    assert settings.max_upload_mb == 10


def test_reads_environment_variables(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("RELATION_NEAR_THRESHOLD", "0.25")
    monkeypatch.setenv("MAX_UPLOAD_MB", "20")
    monkeypatch.setenv("APP_ENV", "production")

    settings = make()

    assert settings.relation_near_threshold == 0.25
    assert settings.max_upload_mb == 20
    assert settings.app_env == "production"


@pytest.mark.parametrize(
    "field, value",
    [
        ("relation_near_threshold", 1.5),
        ("relation_near_threshold", -0.1),
        ("relation_iou_threshold", 0.0),
        ("relation_direction_margin", 1.0),
        ("relation_containment_threshold", 0.0),
        ("max_upload_mb", 0),
        ("max_upload_mb", 101),
        ("api_port", 0),
        ("app_env", "staging"),
    ],
)
def test_rejects_invalid_values(field: str, value: object) -> None:
    with pytest.raises(ValidationError):
        make(**{field: value})


def test_invalid_environment_value_names_the_variable(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("RELATION_IOU_THRESHOLD", "2")

    with pytest.raises(ValidationError) as excinfo:
        make()

    assert "relation_iou_threshold" in str(excinfo.value)


def test_validation_errors_do_not_expose_the_password() -> None:
    with pytest.raises(ValidationError) as excinfo:
        make(neo4j_password="s3cret-value", max_upload_mb=0)

    assert "s3cret-value" not in str(excinfo.value)


def test_password_is_masked_in_repr() -> None:
    settings = make(neo4j_password="s3cret-value")

    assert "s3cret-value" not in repr(settings)
    assert settings.neo4j_password is not None
    assert settings.neo4j_password.get_secret_value() == "s3cret-value"
