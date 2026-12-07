import pytest
from fastapi.testclient import TestClient

from app.config import DEFAULT_DEV_CORS_ORIGINS, parse_cors_origins
from app.main import app


def test_parse_cors_origins_development_defaults():
    origins = parse_cors_origins(None, env="development")
    assert origins == DEFAULT_DEV_CORS_ORIGINS
    assert "*" not in origins


def test_parse_cors_origins_parses_and_deduplicates():
    origins = parse_cors_origins(
        " https://shop.example.com/ , http://localhost:3000 , https://shop.example.com ",
        env="production",
    )
    assert origins == ["https://shop.example.com", "http://localhost:3000"]


def test_parse_cors_origins_rejects_wildcard():
    with pytest.raises(ValueError, match="Wildcard origin"):
        parse_cors_origins("*", env="development")

    with pytest.raises(ValueError, match="Wildcard origin"):
        parse_cors_origins("https://shop.example.com,*", env="production")


def test_parse_cors_origins_requires_explicit_production_origins():
    with pytest.raises(ValueError, match="ENV=production"):
        parse_cors_origins(None, env="production")

    with pytest.raises(ValueError, match="ENV=production"):
        parse_cors_origins("   ", env="production")


def test_cors_allows_configured_origin_and_blocks_unlisted_origin():
    client = TestClient(app)

    allowed = client.get("/api/health", headers={"Origin": "http://localhost:3000"})
    assert allowed.status_code == 200
    assert allowed.headers.get("access-control-allow-origin") == "http://localhost:3000"
    assert allowed.headers.get("access-control-allow-credentials") == "true"

    disallowed = client.get("/api/health", headers={"Origin": "https://evil.example.com"})
    assert disallowed.status_code == 200
    assert "access-control-allow-origin" not in disallowed.headers
