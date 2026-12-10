from collections import deque
from threading import Lock
from typing import Optional

from ru.hse.Account import Account
from ru.hse.IAccountDataSource import IAccountDataSource
from ru.hse.IAuthorizationSource import IAuthorizationSource
from ru.hse.OperationException import OperationException
from ru.hse.OperationResponse import OperationResponse


class AccountManager:
    def __init__(
        self, serv: IAuthorizationSource, server_accounts_data: IAccountDataSource
    ):
        self.server_auth_data: Optional[IAuthorizationSource] = None
        self.server_accounts_data: Optional[IAccountDataSource] = None
        self.exceptions_list: deque[OperationException] = deque()
        self.accounts_lock = Lock()
        self.exceptions_lock = Lock()
        self.active_accounts: dict[str, Account] = {}
        self.init(serv, server_accounts_data)

    @staticmethod
    def get_encoded_password(password: Optional[str] = None) -> Optional[str]:
        return f"encoded_{password}" if password else None

    def init(self, auth_source: IAuthorizationSource, data_source: IAccountDataSource):
        if self.server_auth_data or self.server_accounts_data:
            raise OperationException(
                OperationResponse(code=OperationResponse.ALREADY_INITIATED)
            )
        if not auth_source or not data_source:
            raise OperationException(
                OperationResponse(code=OperationResponse.NULL_ARGUMENT)
            )
        self.server_auth_data = auth_source
        self.server_accounts_data = data_source

    def _authenticate(
        self, login: Optional[str], password: Optional[str], registering: bool
    ) -> Optional[Account]:
        if not login or not password:
            self._record_code(OperationResponse.NULL_ARGUMENT)
            return None
        with self.accounts_lock:
            return self._authenticate_locked(login, password, registering)

    def _authenticate_locked(
        self, login: str, password: str, registering: bool
    ) -> Optional[Account]:
        active = self.active_accounts.get(login)
        if active is not None:
            code = (
                OperationResponse.ALREADY_INITIATED
                if registering
                else OperationResponse.ALREADY_LOGGED
            )
            self._record_code(code, None if registering else active.active_session)
            return None
        encoded = self.get_encoded_password(password)
        if encoded is None:
            self._record_code(OperationResponse.NULL_ARGUMENT)
            return None
        call = self.call_register if registering else self.call_login
        response = call(login, encoded)
        return self._finish_auth(login, response, registering)

    def _finish_auth(
        self, login: str, response: OperationResponse, registering: bool
    ) -> Optional[Account]:
        if response.code == OperationResponse.SUCCEED and isinstance(
            response.body, Account
        ):
            self.active_accounts[login] = response.body
            return response.body
        accepted = {
            OperationResponse.CONNECTION_ERROR,
            OperationResponse.UNDEFINED_ERROR,
            OperationResponse.INCORRECT_RESPONSE,
            OperationResponse.ALREADY_LOGGED,
        }
        if not registering:
            accepted.add(OperationResponse.NO_USER_INCORRECT_PASSWORD)
        if response.code not in accepted:
            response = OperationResponse(OperationResponse.INCORRECT_RESPONSE, response)
        self.register_exception(OperationException(response))
        return None

    def _record_code(self, code: int, body: object = None) -> None:
        self.register_exception(OperationException(OperationResponse(code, body)))

    def register(
        self, login: Optional[str], password: Optional[str]
    ) -> Optional[Account]:
        return self._authenticate(login, password, True)

    def login(self, login: Optional[str], password: Optional[str]) -> Optional[Account]:
        return self._authenticate(login, password, False)

    def _call_auth(
        self, login: str, password: str, registering: bool
    ) -> OperationResponse:
        source = self.server_auth_data
        if source is None:
            return OperationResponse.CONNECTION_ERROR_RESPONSE
        call = source.register if registering else source.login
        response = call(login, password)
        if response.code == OperationResponse.SUCCEED:
            return self._create_account(login, response)
        accepted = {
            OperationResponse.CONNECTION_ERROR,
            OperationResponse.UNDEFINED_ERROR,
        }
        if registering:
            accepted.add(OperationResponse.ALREADY_INITIATED)
        else:
            accepted.update(
                {
                    OperationResponse.NO_USER_INCORRECT_PASSWORD,
                    OperationResponse.ALREADY_LOGGED,
                }
            )
        if response.code in accepted:
            return response
        return OperationResponse(OperationResponse.INCORRECT_RESPONSE, response)

    def _create_account(
        self, login: str, response: OperationResponse
    ) -> OperationResponse:
        answer = response.body
        if not isinstance(answer, int):
            return OperationResponse(OperationResponse.INCORRECT_RESPONSE, response)
        account = Account(login)
        account.active_session = answer
        account.init_data_storage(self.server_accounts_data)
        return OperationResponse(OperationResponse.SUCCEED, account)

    def call_register(self, login: str, password: str) -> OperationResponse:
        return self._call_auth(login, password, True)

    def call_login(self, login: str, password: str) -> OperationResponse:
        return self._call_auth(login, password, False)

    def call_logout(self, account: Account) -> OperationResponse:
        if self.server_auth_data is None:
            return OperationResponse.CONNECTION_ERROR_RESPONSE
        session = account.get_active_session()
        if session is None:
            return OperationResponse(code=OperationResponse.NOT_LOGGED)
        response = self.server_auth_data.logout(account.get_login(), session)
        match response.code:
            case (
                OperationResponse.SUCCEED
                | OperationResponse.CONNECTION_ERROR
                | OperationResponse.UNDEFINED_ERROR
                | OperationResponse.NOT_LOGGED
                | OperationResponse.INCORRECT_SESSION
            ):
                return response
            case _:
                return OperationResponse(
                    code=OperationResponse.INCORRECT_RESPONSE, body=response
                )

    def logout(self, account: Account) -> bool:
        if not account or not account.get_login():
            self.register_exception(
                OperationException(
                    OperationResponse(code=OperationResponse.NULL_ARGUMENT)
                )
            )
            return False
        active_account = self.active_accounts.get(account.get_login())
        if not active_account:
            self.register_exception(
                OperationException(OperationResponse(code=OperationResponse.NOT_LOGGED))
            )
            return False
        response = self.call_logout(active_account)
        if response.code == OperationResponse.SUCCEED:
            del self.active_accounts[account.get_login()]
            return True
        else:
            match response.code:
                case (
                    OperationResponse.CONNECTION_ERROR
                    | OperationResponse.UNDEFINED_ERROR
                    | OperationResponse.NOT_LOGGED
                    | OperationResponse.INCORRECT_SESSION
                    | OperationResponse.INCORRECT_RESPONSE
                ):
                    self.register_exception(OperationException(response))
                case _:
                    self.register_exception(
                        OperationException(
                            OperationResponse(
                                code=OperationResponse.INCORRECT_RESPONSE, body=response
                            )
                        )
                    )
        return False

    def register_exception(self, exception: OperationException):
        with self.exceptions_lock:
            self.exceptions_list.append(exception)

    def get_exceptions(self) -> list[OperationException]:
        with self.exceptions_lock:
            return list(self.exceptions_list)  # Return a copy to avoid modification
