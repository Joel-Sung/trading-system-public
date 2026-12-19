from common.types.exception import MyValueError
from mail.client.email_client import EmailClient, EmailClientType
from mail.client.ses_client import SesClient


class EmailFactory:
    @staticmethod
    def create(
        client_type: EmailClientType,
        dest_email: str | None = None,
    ) -> EmailClient:
        if client_type == EmailClientType.SES:
            if not dest_email:
                raise MyValueError(
                    "An email address must be configured for SES.",
                    email_address=dest_email,
                )
            return SesClient(email_address=dest_email)

        raise NotImplementedError(f"Client type {client_type} is not implemented.")
