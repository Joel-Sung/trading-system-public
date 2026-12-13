import boto3
from mail.client.email_client import EmailClient


class SesClient(EmailClient):
    """
    Sends plain text emails through AWS SES. The address is both the sender and
    the destination, so it must be a verified SES identity.
    """

    def __init__(self, email_address: str) -> None:
        super().__init__()
        self.email_address = email_address
        self.client = boto3.client("ses")

    def send_email(self, subject: str, body: str) -> None:
        self.client.send_email(
            Source=self.email_address,
            Destination={"ToAddresses": [self.email_address]},
            Message={
                "Subject": {"Data": subject, "Charset": "UTF-8"},
                "Body": {"Text": {"Data": body, "Charset": "UTF-8"}},
            },
        )

    def __str__(self) -> str:
        return f"SES Client ({self.email_address})"
