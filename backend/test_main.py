import asyncio
import sys
from pathlib import Path

import httpx
import pytest
from fastapi import HTTPException

sys.path.insert(0, str(Path(__file__).parent))
import main


class FailingAsyncClient:
    def __init__(self, *args, **kwargs):
        pass

    async def __aenter__(self):
        return self

    async def __aexit__(self, *args):
        return False

    async def get(self, url):
        raise httpx.ConnectError(
            f"connection failed for https://api.webz.io/newsApiLite?token=do-not-leak",
            request=httpx.Request("GET", url),
        )


def test_upstream_request_error_does_not_expose_api_token(monkeypatch, capsys):
    monkeypatch.setattr(main, "WEBZ_API_KEY", "do-not-leak")
    monkeypatch.setattr(main.httpx, "AsyncClient", FailingAsyncClient)

    with pytest.raises(HTTPException) as error:
        asyncio.run(main.get_news())

    assert error.value.status_code == 503
    assert "do-not-leak" not in error.value.detail
    assert "https://api.webz.io" not in error.value.detail
    assert "do-not-leak" not in capsys.readouterr().out
