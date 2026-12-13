from datetime import datetime

from common.types.system import SystemOrder
from mail.email_service import EmailService


class StubEmailService(EmailService):
    """Email service for backtests. Sends nothing and has no email client."""

    def __init__(self) -> None:
        pass

    def send_email_report(
        self, system_orders: list[SystemOrder], dt: datetime | None = None
    ) -> None:
        pass

    def send_exception_report(self, step: str, details: str, dt: datetime) -> None:
        pass

    def __str__(self) -> str:
        return "Stub Email Service"
