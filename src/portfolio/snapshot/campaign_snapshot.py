from dataclasses import dataclass
from datetime import datetime

from common.types.market import TradeType
from common.types.mode import Mode
from common.types.sector import Sector
from common.types.ticker import Ticker
from portfolio.campaign import Campaign
from portfolio.snapshot.leg_snapshot import LegSnapshot
from portfolio.snapshot.snapshot import Snapshot


@dataclass(frozen=True)
class CampaignSnapshot(Snapshot):
    timestamp: datetime

    campaign_id: str
    ticker: Ticker
    sector: Sector
    trade_type: TradeType
    mode: Mode

    entry_datetime: datetime
    capital_invested: float

    is_open: bool

    exit_datetime: datetime | None
    capital_returned: float

    main_leg_state: LegSnapshot

    @classmethod
    def from_campaign(
        cls,
        campaign: Campaign,
        timestamp: datetime,
    ) -> "CampaignSnapshot":
        return cls(
            timestamp=timestamp,
            campaign_id=campaign.campaign_id,
            ticker=campaign.ticker,
            sector=campaign.sector,
            trade_type=campaign.trade_type,
            mode=campaign.mode,
            entry_datetime=campaign.entry_datetime,
            capital_invested=round(campaign.capital_invested, 3),
            is_open=campaign.is_open,
            exit_datetime=campaign.exit_datetime,
            capital_returned=round(campaign.capital_returned, 3),
            main_leg_state=None
            if campaign.main_leg is None
            else LegSnapshot.from_leg(campaign.main_leg, timestamp),
        )
