"""Public API entry points; see reports/analysis.md for each justification.

This file is input to Vulture only, and is never imported by the application.
"""

from ru.hse.client.ApiClient import ApiClient
from ru.hse.client.Client import Client
from ru.hse.IAuthorizationSource import IAuthorizationSource
from ru.hse.OperationResponse import OperationResponse

Client
Client.get_account_manager
ApiClient.ping
IAuthorizationSource.ping

# Named singleton responses are part of the existing public protocol API.
OperationResponse.ACCOUNT_MANAGER_RESPONSE
OperationResponse.NO_USER_INCORRECT_PASSWORD_RESPONSE
OperationResponse.UNDEFINED_ERROR_RESPONSE
OperationResponse.INCORRECT_SESSION_RESPONSE
OperationResponse.SUCCEED_RESPONSE
OperationResponse.NO_MONEY_RESPONSE
OperationResponse.ENCODING_ERROR_RESPONSE
OperationResponse.ALREADY_INITIATED_RESPONSE
OperationResponse.NULL_ARGUMENT_EXCEPTION
