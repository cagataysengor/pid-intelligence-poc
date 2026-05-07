import pytest

from app.api.routes import health


@pytest.fixture
def anyio_backend() -> str:
    return "asyncio"


@pytest.mark.anyio
async def test_health_endpoint() -> None:
    response = await health()

    assert response.status == "ok"
