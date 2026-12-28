import pytest
from pydantic import ValidationError

from app.core.config import Settings

VALID_ENV = {
    "POSTGRES_HOST": "db.example",
    "POSTGRES_PORT": "5432",
    "POSTGRES_USER": "user",
    "POSTGRES_PASSWORD": "s3cret@/:",
    "POSTGRES_DB": "inspections",
}


@pytest.fixture(autouse=True)
def valid_env(monkeypatch: pytest.MonkeyPatch) -> None:
    for name, value in VALID_ENV.items():
        monkeypatch.setenv(name, value)
    monkeypatch.delenv("POSTGRES_SSL_MODE", raising=False)


def test_settings_load_from_environment() -> None:
    url = Settings(_env_file=None).database_url

    assert url.drivername == "postgresql+asyncpg"
    assert url.host == "db.example"
    assert url.port == 5432
    assert url.username == "user"
    assert url.password == "s3cret@/:"
    assert url.database == "inspections"
    assert url.query == {}


def test_environment_takes_precedence_over_env_file(
    monkeypatch: pytest.MonkeyPatch, tmp_path
) -> None:
    env_file = tmp_path / ".env"
    env_file.write_text("POSTGRES_HOST=from-file\nPOSTGRES_DB=from-file\n")
    monkeypatch.delenv("POSTGRES_HOST")

    settings = Settings(_env_file=env_file)

    assert settings.postgres_host == "from-file"
    assert settings.postgres_db == "inspections"


@pytest.mark.parametrize("name", VALID_ENV)
def test_every_setting_is_required(monkeypatch: pytest.MonkeyPatch, name: str) -> None:
    monkeypatch.delenv(name)

    with pytest.raises(ValidationError, match=name.lower()):
        Settings(_env_file=None)


@pytest.mark.parametrize("name", VALID_ENV)
def test_empty_settings_are_rejected(monkeypatch: pytest.MonkeyPatch, name: str) -> None:
    monkeypatch.setenv(name, "")

    with pytest.raises(ValidationError, match=name.lower()):
        Settings(_env_file=None)


@pytest.mark.parametrize("port", ["0", "65536", "not-a-port"])
def test_invalid_port_is_rejected(monkeypatch: pytest.MonkeyPatch, port: str) -> None:
    monkeypatch.setenv("POSTGRES_PORT", port)

    with pytest.raises(ValidationError, match="postgres_port"):
        Settings(_env_file=None)


@pytest.mark.parametrize("mode", ["require", "verify-ca", "verify-full"])
def test_ssl_mode_is_passed_to_the_driver(monkeypatch: pytest.MonkeyPatch, mode: str) -> None:
    monkeypatch.setenv("POSTGRES_SSL_MODE", mode)

    assert Settings(_env_file=None).database_url.query == {"ssl": mode}


@pytest.mark.parametrize("mode", ["", "prefer", "allow", "disable", "typo"])
def test_ssl_mode_that_allows_plaintext_is_rejected(
    monkeypatch: pytest.MonkeyPatch, mode: str
) -> None:
    monkeypatch.setenv("POSTGRES_SSL_MODE", mode)

    with pytest.raises(ValidationError, match="postgres_ssl_mode"):
        Settings(_env_file=None)


def test_password_is_not_exposed(monkeypatch: pytest.MonkeyPatch) -> None:
    settings = Settings(_env_file=None)
    for text in (repr(settings), str(settings.database_url), repr(settings.database_url)):
        assert "s3cret" not in text

    monkeypatch.setenv("POSTGRES_PORT", "invalid")
    with pytest.raises(ValidationError) as error:
        Settings(_env_file=None)
    assert "s3cret" not in str(error.value)
