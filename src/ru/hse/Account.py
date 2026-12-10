from typing import Optional

from ru.hse.IAccountDataSource import IAccountDataSource
from ru.hse.OperationResponse import OperationResponse


class Account:
    def __init__(self, login: str):
        self.storage: "Optional[IAccountDataSource]" = None
        self.login = login
        self.active_session: Optional[int] = None

    def get_login(self) -> str:
        return self.login

    def get_active_session(self):
        return self.active_session

    def _available(self) -> Optional[OperationResponse]:
        if self.storage is None:
            return OperationResponse.CONNECTION_ERROR_RESPONSE
        if self.active_session is None:
            return OperationResponse.NOT_LOGGED_RESPONSE
        return None

    @staticmethod
    def _validate(
        response: OperationResponse, accepted: set[int], numeric: set[int]
    ) -> OperationResponse:
        if response.code in accepted:
            codes = OperationResponse
            canonical = {
                codes.CONNECTION_ERROR: codes.CONNECTION_ERROR_RESPONSE,
                codes.NOT_LOGGED: codes.NOT_LOGGED_RESPONSE,
                codes.INCORRECT_SESSION: codes.INCORRECT_SESSION_RESPONSE,
            }
            return canonical.get(response.code, response)
        if response.code in numeric and isinstance(response.body, float):
            return OperationResponse(response.code, response.body)
        return OperationResponse(OperationResponse.INCORRECT_RESPONSE, response)

    def _perform(self, operation: str, amount: float = 0.0) -> OperationResponse:
        unavailable = self._available()
        if unavailable is not None:
            return unavailable
        storage, session = self.storage, self.active_session
        if storage is None or session is None:
            return OperationResponse.CONNECTION_ERROR_RESPONSE
        if operation == "withdraw":
            return self._validate_money(
                storage.withdraw(self.login, session, amount), operation
            )
        elif operation == "deposit":
            return self._validate_money(
                storage.deposit(self.login, session, amount), operation
            )
        return self._validate_money(storage.get_balance(self.login, session), operation)

    def _validate_money(
        self, response: OperationResponse, operation: str
    ) -> OperationResponse:
        accepted = {
            OperationResponse.CONNECTION_ERROR,
            OperationResponse.NOT_LOGGED,
            OperationResponse.UNDEFINED_ERROR,
        }
        numeric = {OperationResponse.SUCCEED}
        if operation != "deposit":
            accepted.add(OperationResponse.INCORRECT_SESSION)
        if operation == "withdraw":
            numeric.add(OperationResponse.NO_MONEY)
        return self._validate(response, accepted, numeric)

    def withdraw(self, amount: float) -> OperationResponse:
        return self._perform("withdraw", amount)

    def deposit(self, amount: float) -> OperationResponse:
        return self._perform("deposit", amount)

    def get_balance(self) -> OperationResponse:
        return self._perform("balance")

    def init_data_storage(self, accounts_data: Optional[IAccountDataSource]):
        self.storage = accounts_data
