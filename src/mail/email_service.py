from datetime import datetime

from botocore.exceptions import BotoCoreError, ClientError
from common.types.system import SystemOrder
from common.util.logger_util import Logger, LogLevel
from mail.client.email_client import EmailClient

HEADERS = ("Ticker", "Action", "Type", "Qty", "Limit", "Stop")


class EmailService:
    """
    Interface layer between the trading engine and an EmailClient.
    Owns the content of the emails so that EmailClient only exposes a basic send call.
    """

    def __init__(self, email_client: EmailClient, logger: Logger):
        self.email_client = email_client
        self.logger = logger

    def send_email_report(
        self, system_orders: list[SystemOrder], dt: datetime | None = None
    ) -> None:
        """Failures to send are logged, not raised, so they never stop a trading run."""
        if dt is None:
            dt = datetime.now()

        subject = f"Trading report ({dt:%Y-%m-%d}): {len(system_orders)} order(s)"
        try:
            self.email_client.send_email(subject, self.format_orders(system_orders, dt))
        except (ClientError, BotoCoreError) as error:
            self.logger.log(
                source="EmailService",
                log_datetime=dt,
                log_level=LogLevel.ERROR,
                message="Failed to send email report",
                additional_info={"error": repr(error)},
            )
            return

    @staticmethod
    def format_orders(
        system_orders: list[SystemOrder], dt: datetime | None = None
    ) -> str:
        lines = ["Trading report"]
        if dt is not None:
            lines.append(f"Run time: {dt:%Y-%m-%d %H:%M:%S}")
        lines.append(f"System orders: {len(system_orders)}")
        lines.append("")

        if not system_orders:
            lines.append("No orders were created.")
            return "\n".join(lines)

        rows = [
            (
                str(order.ticker),
                str(order.action),
                str(order.order_type),
                f"{order.quantity:g}",
                EmailService._format_price(order.limit_price),
                EmailService._format_price(order.stop_price),
            )
            for order in system_orders
        ]
        widths = [
            max(len(row[i]) for row in [HEADERS, *rows]) for i in range(len(HEADERS))
        ]

        def format_row(row: tuple[str, ...]) -> str:
            return "  ".join(
                cell.rjust(width) if i >= 3 else cell.ljust(width)
                for i, (cell, width) in enumerate(zip(row, widths))
            ).rstrip()

        lines.append(format_row(HEADERS))
        lines.append("  ".join("-" * width for width in widths))
        lines.extend(format_row(row) for row in rows)
        return "\n".join(lines)

    @staticmethod
    def _format_price(price: float | None) -> str:
        return "-" if price is None else f"{price:,.2f}"

    def __str__(self) -> str:
        return f"Email Service ({self.email_client})"
