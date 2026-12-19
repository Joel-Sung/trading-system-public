from abc import ABC, abstractmethod
from enum import StrEnum


class EmailClientType(StrEnum):
    SES = "ses"


class EmailClient(ABC):
    """
    Parent class of all email clients. Children implement the basic send call
    for their backend.
    """

    def __init__(self) -> None:
        pass

    @abstractmethod
    def send_email(self, subject: str, body: str) -> None: ...
