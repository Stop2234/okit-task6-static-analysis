import base64
import struct
from typing import Any, ClassVar

from javaobj import load
from io import BytesIO


class OperationResponse:
    # Константы кодов
    SUCCEED = 0
    ALREADY_LOGGED = 1
    NOT_LOGGED = 2
    NO_USER_INCORRECT_PASSWORD = 3
    INCORRECT_RESPONSE = 4
    UNDEFINED_ERROR = 5
    INCORRECT_SESSION = 6
    NO_MONEY = 7
    ENCODING_ERROR = 8
    ALREADY_INITIATED = 9
    NULL_ARGUMENT = 10
    CONNECTION_ERROR = 11

    # Предопределенные экземпляры
    ACCOUNT_MANAGER_RESPONSE: ClassVar["OperationResponse"]
    NO_USER_INCORRECT_PASSWORD_RESPONSE: ClassVar["OperationResponse"]
    UNDEFINED_ERROR_RESPONSE: ClassVar["OperationResponse"]
    NOT_LOGGED_RESPONSE: ClassVar["OperationResponse"]
    INCORRECT_SESSION_RESPONSE: ClassVar["OperationResponse"]
    SUCCEED_RESPONSE: ClassVar["OperationResponse"]
    NO_MONEY_RESPONSE: ClassVar["OperationResponse"]
    ENCODING_ERROR_RESPONSE: ClassVar["OperationResponse"]
    ALREADY_INITIATED_RESPONSE: ClassVar["OperationResponse"]
    NULL_ARGUMENT_EXCEPTION: ClassVar["OperationResponse"]
    CONNECTION_ERROR_RESPONSE: ClassVar["OperationResponse"]

    def __init__(self, code: int, body: Any = None):
        self.code = code
        self.body = body

    def to_result_string(self) -> str:
        sb = str(self.code)
        if self.body is not None:
            if isinstance(self.body, OperationResponse):
                sb += "|3|" + self.body.to_result_string()
            elif isinstance(self.body, str):
                sb += "|1|" + self.body
            else:
                sb += "|2|" + self._response_to_string(self.body)
        return sb

    @classmethod
    def from_string(cls, string: str) -> "OperationResponse":
        try:
            return cls._parse(string)
        except (ValueError, RuntimeError):
            return cls(cls.UNDEFINED_ERROR, string)

    @classmethod
    def _parse(cls, value: str) -> "OperationResponse":
        parts = value.split("|", 2)
        code = int(parts[0])
        if code < 0:
            raise ValueError("Negative response code")
        if len(parts) == 1:
            return cls(code)
        if len(parts) != 3:
            raise ValueError("Missing response body")
        mode, payload = int(parts[1]), parts[2]
        if mode == 1:
            return cls(code, payload)
        if mode == 2:
            return cls(code, cls._response_from_string(payload))
        if mode == 3:
            return cls(code, cls._parse(payload))
        raise ValueError("Unknown response mode")

    @classmethod
    def code_to_error_message(cls, code: int) -> str:
        messages = {
            cls.SUCCEED: "SUCCEED",
            cls.ALREADY_LOGGED: "ALREADY LOGGED OR REGISTERED",
            cls.NOT_LOGGED: "NOT LOGGED",
            cls.NO_USER_INCORRECT_PASSWORD: "INCORRECT PASSWORD OR NO SUCH USER",
            cls.INCORRECT_RESPONSE: "INCORRECT RESPONCE",
            cls.UNDEFINED_ERROR: "UNDEFINED ERROR",
            cls.INCORRECT_SESSION: "INCORRECT SESSION NUMBER",
            cls.NO_MONEY: "NOT ENOUGH MONEYS ON BALANCE",
            cls.ENCODING_ERROR: "ENCODING CANNOT BE MADE",
            cls.ALREADY_INITIATED: "ACCOUNT WAS ALREADY INITIATED",
            cls.NULL_ARGUMENT: "Null argument is prohibited",
            cls.CONNECTION_ERROR: "No connection to server",
        }
        return messages.get(code, f"CODE_{code}")

    def __str__(self) -> str:
        sb = self.code_to_error_message(self.code)
        if self.body is not None:
            sb += f"[{str(self.body)}]"
            return sb
        return sb

    @staticmethod
    def _response_to_string(obj: Any) -> str:
        # Java serialization of the numeric wrappers used by the server protocol.
        # No executable Python object deserialization or pickle format is involved.
        if type(obj) is float:
            name, uid, field, payload = (
                "java.lang.Double",
                "80b3c24a296bfb04",
                b"D",
                struct.pack(">d", obj),
            )
        elif type(obj) is int:
            name, uid, field, payload = (
                "java.lang.Long",
                "3b8be490cc8f23df",
                b"J",
                struct.pack(">q", obj),
            )
        else:
            raise RuntimeError("Only float and int protocol bodies are supported")
        encoded_name = name.encode("ascii")
        serialized = (
            b"\xac\xed\x00\x05\x73\x72"
            + struct.pack(">H", len(encoded_name))
            + encoded_name
            + bytes.fromhex(uid)
            + b"\x02\x00\x01"
            + field
            + b"\x00\x05value\x78\x72\x00\x10java.lang.Number"
            + bytes.fromhex("86ac951d0b94e08b")
            + b"\x02\x00\x00\x78\x70"
            + payload
        )
        return base64.b64encode(serialized).decode("ascii")

    @staticmethod
    def _response_from_string(string: str) -> Any:
        try:
            data = base64.b64decode(string, validate=True)
            file_like = BytesIO(data)
            java_obj = load(file_like)
            return java_obj.value
        except Exception as e:
            raise RuntimeError(f"Deserialization error: {e}")


# Инициализация статических экземпляров после определения класса
OperationResponse.ACCOUNT_MANAGER_RESPONSE = OperationResponse(
    OperationResponse.ALREADY_LOGGED, None
)
OperationResponse.NO_USER_INCORRECT_PASSWORD_RESPONSE = OperationResponse(
    OperationResponse.NO_USER_INCORRECT_PASSWORD, None
)
OperationResponse.UNDEFINED_ERROR_RESPONSE = OperationResponse(
    OperationResponse.UNDEFINED_ERROR, None
)
OperationResponse.NOT_LOGGED_RESPONSE = OperationResponse(
    OperationResponse.NOT_LOGGED, None
)
OperationResponse.INCORRECT_SESSION_RESPONSE = OperationResponse(
    OperationResponse.INCORRECT_SESSION, None
)
OperationResponse.SUCCEED_RESPONSE = OperationResponse(OperationResponse.SUCCEED, None)
OperationResponse.NO_MONEY_RESPONSE = OperationResponse(
    OperationResponse.NO_MONEY, None
)
OperationResponse.ENCODING_ERROR_RESPONSE = OperationResponse(
    OperationResponse.ENCODING_ERROR, None
)
OperationResponse.ALREADY_INITIATED_RESPONSE = OperationResponse(
    OperationResponse.ALREADY_INITIATED, None
)
OperationResponse.NULL_ARGUMENT_EXCEPTION = OperationResponse(
    OperationResponse.NULL_ARGUMENT, None
)
OperationResponse.CONNECTION_ERROR_RESPONSE = OperationResponse(
    OperationResponse.CONNECTION_ERROR, None
)
