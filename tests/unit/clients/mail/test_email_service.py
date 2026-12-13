from datetime import datetime
from unittest.mock import MagicMock

from botocore.exceptions import ClientError
from common.types.market import Action, OrderType
from common.types.system import SystemOrder
from common.types.ticker import Ticker
from common.util.logger_util import LogLevel
from mail.email_service import EmailService
from mail.stub_email_service import StubEmailService

DT = datetime(2026, 1, 6, 9, 30)


def make_orders() -> list[SystemOrder]:
    return [
        SystemOrder(Ticker.AAPL, Action.BUY, OrderType.MKT, 10.0, DT),
        SystemOrder(
            Ticker.NVDA, Action.SELL, OrderType.LMT_STP, 5.0, DT, 1234.5, 1000.0
        ),
    ]


def test_send_email_report_formats_orders_into_body():
    client = MagicMock()

    EmailService(client, MagicMock()).send_email_report(make_orders(), DT)

    subject, body = client.send_email.call_args.args
    assert subject == "Trading report (2026-01-06): 2 order(s)"
    assert "AAPL" in body and "NVDA" in body
    assert "1,234.50" in body and "1,000.00" in body


def test_send_email_report_without_orders():
    client = MagicMock()

    EmailService(client, MagicMock()).send_email_report([], DT)

    assert "No orders were created." in client.send_email.call_args.args[1]


def test_send_email_report_logs_ses_failure_instead_of_raising():
    client = MagicMock()
    client.send_email.side_effect = ClientError(
        {"Error": {"Code": "MessageRejected", "Message": "rejected"}}, "SendEmail"
    )
    logger = MagicMock()

    EmailService(client, logger).send_email_report(make_orders(), DT)

    assert logger.log.call_args.kwargs["log_level"] == LogLevel.ERROR


def test_stub_email_service_does_nothing():
    StubEmailService().send_email_report(make_orders(), DT)
