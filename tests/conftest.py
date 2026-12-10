import pytest

from api.auth import get_current_user_id
from api.main import app


@pytest.fixture(autouse=True)
def authenticate_api_requests():
    app.dependency_overrides[get_current_user_id] = lambda: "test-user"
    yield
    app.dependency_overrides.pop(get_current_user_id, None)
