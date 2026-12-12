from datetime import datetime

from portfolio.campaign import Campaign
from portfolio.leg import Leg
from portfolio.portfolio import Portfolio
from storage import mappers
from storage.client.storage_client import FileType, StorageClient


class StorageService:
    """
    Interface layer between the trading engine and a StorageClient.
    Owns the use cases (e.g. store/retrieve portfolio state) and the names of the
    files they use, so that StorageClient only exposes basic storage calls.
    """

    PORTFOLIO_FILE_NAME = "system_portfolio.csv"
    CAMPAIGN_FILE_NAME = "system_campaigns.csv"
    LEG_FILE_NAME = "system_legs.csv"

    def __init__(
        self, storage_client: StorageClient, file_type: FileType = FileType.CSV
    ):
        self.storage_client = storage_client
        self.file_type = file_type

    def save_portfolio(
        self,
        portfolio: Portfolio,
        portfolio_file_name: str = PORTFOLIO_FILE_NAME,
        campaign_file_name: str = CAMPAIGN_FILE_NAME,
        leg_file_name: str = LEG_FILE_NAME,
    ) -> None:
        self.storage_client.save_data(
            portfolio, portfolio_file_name, file_type=self.file_type
        )
        campaigns = portfolio.open_trade_campaigns + portfolio.closed_trade_campaigns
        self.storage_client.save_data(
            campaigns, campaign_file_name, file_type=self.file_type
        )
        legs = [l for c in campaigns for l in (c.open_legs + c.closed_legs)]
        self.storage_client.save_data(legs, leg_file_name, file_type=self.file_type)

    def backup_portfolio(
        self,
        timestamp: datetime,
        portfolio_file_name: str = PORTFOLIO_FILE_NAME,
        campaign_file_name: str = CAMPAIGN_FILE_NAME,
        leg_file_name: str = LEG_FILE_NAME,
    ) -> None:
        """Backs up whichever portfolio files exist; missing files are skipped."""
        for file_name in (portfolio_file_name, campaign_file_name, leg_file_name):
            if self.storage_client.does_data_exist(file_name):
                self.storage_client.backup_data(file_name, timestamp=timestamp)

    def get_portfolio(
        self,
        portfolio_file_name: str = PORTFOLIO_FILE_NAME,
        campaign_file_name: str = CAMPAIGN_FILE_NAME,
        leg_file_name: str = LEG_FILE_NAME,
    ) -> Portfolio | None:
        portfolios: list[Portfolio] = self.storage_client.get_data(
            portfolio_file_name, mappers.map_portfolio, file_type=self.file_type
        )
        if not portfolios:
            return None

        portfolio = portfolios[0]
        campaigns: list[Campaign] = self.storage_client.get_data(
            campaign_file_name, mappers.map_campaign, file_type=self.file_type
        )
        legs: list[Leg] = self.storage_client.get_data(
            leg_file_name, mappers.map_leg, file_type=self.file_type
        )

        # Reconstruct the portfolio -> campaigns -> legs tree
        for campaign in campaigns:
            campaign_legs = [l for l in legs if l.campaign_id == campaign.campaign_id]
            campaign.open_legs = [l for l in campaign_legs if l.is_open]
            campaign.closed_legs = [l for l in campaign_legs if not l.is_open]
            target_list = (
                portfolio.open_trade_campaigns
                if campaign.is_open
                else portfolio.closed_trade_campaigns
            )
            target_list.append(campaign)

        return portfolio

    def __str__(self) -> str:
        return f"Storage Service ({self.storage_client})"
