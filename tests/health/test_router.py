from httpx import ASGITransport, AsyncClient
from sqlalchemy.exc import OperationalError

from src.database import get_session
from src.main import create_app


async def test_health_ok(client: AsyncClient) -> None:
    response = await client.get("/api/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok", "database": "ok"}


async def test_health_returns_503_in_the_error_envelope_when_db_is_down() -> None:
    class BrokenSession:
        async def execute(self, *args: object, **kwargs: object) -> None:
            raise OperationalError("SELECT 1", {}, Exception("connection refused"))

    app = create_app()
    app.dependency_overrides[get_session] = lambda: BrokenSession()
    transport = ASGITransport(app=app)

    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/api/health")

    assert response.status_code == 503
    assert response.json() == {
        "error": {"code": "database_unavailable", "message": "database is unavailable"}
    }
