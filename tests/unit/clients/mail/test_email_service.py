from datetime import datetime
from unittest.mock import MagicMock, patch

import pytest
from botocore.exceptions import ClientError
from common.types.market import Action, OrderType
from common.types.system import SystemOrder
from common.types.ticker import Ticker
from mail.client.email_client import EmailClientType
from mail.client.email_factory import EmailFactory
from mail.client.ses_client import SesClient
from mail.email_service import EmailService
from mail.stub_email_service import StubEmailService

DT = datetime(2026, 1, 6, 9, 30)


def test_email_factory_creates_ses_client():
    with patch("mail.client.ses_client.boto3.client") as create_client:
        client = EmailFactory.create(EmailClientType.SES, "user@example.com")

    assert isinstance(client, SesClient)
    create_client.assert_called_once_with("ses")


def test_email_factory_requires_destination():
    with pytest.raises(ValueError, match="address"):
        EmailFactory.create(EmailClientType.SES)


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


def test_send_email_report_propagates_ses_failure():
    client = MagicMock()
    error = ClientError(
        {"Error": {"Code": "MessageRejected", "Message": "rejected"}}, "SendEmail"
    )
    client.send_email.side_effect = error

    with pytest.raises(ClientError) as raised:
        EmailService(client, MagicMock()).send_email_report(make_orders(), DT)

    assert raised.value is error


def test_send_exception_report_includes_step_and_details():
    client = MagicMock()

    EmailService(client, MagicMock()).send_exception_report(
        "place system orders", "RuntimeError: broker unavailable", DT
    )

    subject, body = client.send_email.call_args.args
    assert "place system orders" in subject
    assert "place system orders" in body
    assert "RuntimeError: broker unavailable" in body
    assert "2026-01-06 09:30:00" in body


def test_stub_email_service_does_nothing():
    StubEmailService().send_email_report(make_orders(), DT)
    StubEmailService().send_exception_report("step", "error", DT)
