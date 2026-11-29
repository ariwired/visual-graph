"""Controlled failures: wrong credentials and an unavailable database (issue #20)."""

import time

import pytest
from neo4j.exceptions import AuthError, ServiceUnavailable
from pydantic import SecretStr

from visual_graph.config import Settings
from visual_graph.graph.connection import create_driver, verify_connection

pytestmark = pytest.mark.integration

# Generous bound for CI runners; a refused connection normally fails in milliseconds.
FAIL_FAST_SECONDS = 15


def test_wrong_password_raises_auth_error() -> None:
    settings = Settings().model_copy(
        update={"neo4j_password": SecretStr("definitely-not-the-password")}
    )
    driver = create_driver(settings)
    started = time.monotonic()
    try:
        with pytest.raises(AuthError):
            verify_connection(driver)
    finally:
        driver.close()

    assert time.monotonic() - started < FAIL_FAST_SECONDS


def test_unavailable_database_fails_fast_with_clear_error() -> None:
    settings = Settings().model_copy(update={"neo4j_uri": "bolt://127.0.0.1:1"})
    driver = create_driver(settings)
    started = time.monotonic()
    try:
        with pytest.raises(ServiceUnavailable):
            verify_connection(driver)
    finally:
        driver.close()

    assert time.monotonic() - started < FAIL_FAST_SECONDS
