import math
from unittest.mock import Mock, patch

import pytest
import requests

from ru.hse.OperationResponse import OperationResponse as R
from ru.hse.client.ApiClient import ApiClient
from ru.hse.client.AccountManager import AccountManager
from ru.hse.IAccountDataSource import IAccountDataSource
from ru.hse.IAuthorizationSource import IAuthorizationSource


@pytest.mark.parametrize("value", [0, 1, -3, 2**40, 0.0, 12.5, -0.5])
def test_java_numeric_wire_roundtrip(value):
    response = R.from_string(R(R.SUCCEED, value).to_result_string())
    assert response.code == R.SUCCEED
    assert response.body == value


@pytest.mark.parametrize("text", ["", "-1", "x", "0|2|!", "0|99|x", "0|1"])
def test_malformed_wire_returns_error(text):
    response = R.from_string(text)
    assert response.code == R.UNDEFINED_ERROR
    assert response.body == text


def test_nested_wire_response_and_string_representation():
    response = R(R.INCORRECT_RESPONSE, R(R.NO_MONEY, 1.5))
    parsed = R.from_string(response.to_result_string())
    assert parsed.code == R.INCORRECT_RESPONSE
    assert parsed.body.code == R.NO_MONEY
    assert parsed.body.body == 1.5
    assert "1.5" in str(parsed)


def test_nan_wire_roundtrip():
    response = R.from_string(R(R.SUCCEED, float("nan")).to_result_string())
    assert math.isnan(response.body)


def test_unsupported_body_rejected():
    with pytest.raises(RuntimeError):
        R(R.SUCCEED, object()).to_result_string()


def test_request_keeps_tls_verification_and_timeout():
    response = Mock(text="0")
    with patch("ru.hse.client.ApiClient.requests.post", return_value=response) as post:
        assert ApiClient("https://example.invalid").deposit("user", 1, 1.0).code == 0
    assert post.call_args.kwargs["timeout"] == 10
    assert post.call_args.kwargs.get("verify", True) is True
    response.raise_for_status.assert_called_once()


@pytest.mark.parametrize(
    "exception,code",
    [
        (requests.ConnectionError("offline"), R.CONNECTION_ERROR),
        (requests.Timeout("slow"), R.UNDEFINED_ERROR),
        (requests.HTTPError("bad status"), R.UNDEFINED_ERROR),
    ],
)
def test_transport_errors(exception, code):
    with patch("ru.hse.client.ApiClient.requests.post", side_effect=exception):
        response = ApiClient("https://example.invalid").get_balance("user", 1)
    assert response.code == code


def test_ping_uses_tcp_without_shell():
    with patch("ru.hse.client.ApiClient.socket.create_connection") as connect:
        assert ApiClient("http://localhost:7000").ping("localhost", 2)
    connect.assert_called_once_with(("localhost", 7000), timeout=2)


def test_registration_accepts_zero_session_from_real_server():
    auth, data = Mock(spec=IAuthorizationSource), Mock(spec=IAccountDataSource)
    auth.register.return_value = R(R.SUCCEED, 0)
    auth.logout.return_value = R(R.SUCCEED)
    manager = AccountManager(auth, data)
    account = manager.register("new-user", "test-value")
    assert account is not None
    assert account.active_session == 0
    assert manager.logout(account)
    auth.logout.assert_called_once_with("new-user", 0)
