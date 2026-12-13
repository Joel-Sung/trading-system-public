from abc import ABC, abstractmethod
from enum import StrEnum

from common.types.exception import MyValueError


class EmailClientType(StrEnum):
    SES = "ses"


class EmailClient(ABC):
    """
    Parent class of all email clients. Children implement the basic send call
    for their backend; `create` builds the child matching an EmailClientType.
    """

    def __init__(self) -> None:
        pass

    @staticmethod
    def create(
        client_type: EmailClientType,
        dest_email: str | None = None,
    ) -> "EmailClient":
        # Imported here because the children import this module
        if client_type == EmailClientType.SES:
            from mail.client.ses_client import SesClient

            if not dest_email:
                raise MyValueError(
                    "An email address must be configured for SES.",
                    email_address=dest_email,
                )
            return SesClient(email_address=dest_email)

        raise NotImplementedError(f"Client type {client_type} is not implemented.")

    @abstractmethod
    def send_email(self, subject: str, body: str) -> None: ...
