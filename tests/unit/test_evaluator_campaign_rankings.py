from datetime import datetime
from types import SimpleNamespace as Closed
from unittest.mock import Mock

from common.types.market import TradeType
from common.types.ticker import Ticker
from evaluator.evaluator import SystemEvaluator
from portfolio.leg import Leg
from portfolio.snapshot.leg_snapshot import LegSnapshot
from portfolio.snapshot.portfolio_snapshot import PortfolioSnapshot


def make_snapshot(
    campaign_id: str, direction: TradeType, profit_r: float, profit: float
) -> LegSnapshot:
    now = datetime(2026, 1, 1)
    leg = Leg(campaign_id, 0, Ticker.AAPL, direction, 100, 1, now, 90)
    leg.is_open = False
    leg.exit_datetime = now
    leg.profit_in_r = profit_r
    leg.absolute_profit = profit
    return LegSnapshot.from_leg(leg, now)


def closed(*campaign_ids: str) -> list:
    return [Closed(campaign_id=campaign_id) for campaign_id in campaign_ids]


def portfolio_snapshots() -> list[PortfolioSnapshot]:
    return [
        PortfolioSnapshot(datetime(year, 1, 1), 1000, 1000, 1000, 0, 0, {})
        for year in (2025, 2026)
    ]


def test_campaign_rankings_sum_legs_and_select_nearest_ranks():
    long = TradeType.LONG
    short = TradeType.SHORT
    snapshots = [
        make_snapshot("a", long, -2, -100),
        make_snapshot("b", short, 0, 40),
        make_snapshot("bb", short, 0, -50),
        make_snapshot("c", long, 3, 300),
        make_snapshot("c", long, -2, -100),
        make_snapshot("d", short, 2, 10),
        make_snapshot("e", long, 5, 1),
        # A campaign can have closed legs while another leg is still open or pending.
        make_snapshot("still-open", long, 100, 1000),
    ]
    evaluator = SystemEvaluator(
        snapshots, portfolio_snapshots(), Mock(), closed("a", "b", "bb", "c", "d", "e")
    )
    rankings = evaluator._get_campaign_rankings()

    def ids(title: str) -> list[str]:
        return [performance.campaign_id for _, performance in rankings[title]]

    expected_labels = [
        "Least profitable",
        *(f"{percentile}th percentile" for percentile in range(5, 100, 5)),
        "Most profitable",
    ]
    for title in rankings:
        assert [label for label, _ in rankings[title]] == expected_labels

    assert ids("ALL CAMPAIGN RANKINGS")[0] == "a"
    assert ids("ALL CAMPAIGN RANKINGS")[-1] == "e"
    assert ids("LONG CAMPAIGN RANKINGS")[0] == "a"
    assert ids("LONG CAMPAIGN RANKINGS")[-1] == "e"
    assert ids("SHORT CAMPAIGN RANKINGS")[0] == "b"
    assert ids("SHORT CAMPAIGN RANKINGS")[-1] == "d"
    median_long = dict(rankings["LONG CAMPAIGN RANKINGS"])["50th percentile"]
    assert median_long.total_profit_in_r == 1
    assert median_long.total_absolute_profit == 200

    report = evaluator.evaluate()
    assert "LONG CAMPAIGN RANKINGS" in report
    assert "50th percentile    | c " in report
    assert "1.000 |           200.000" in report
    assert "still-open" not in report


def test_empty_and_single_campaign_rankings():
    evaluator = SystemEvaluator([], portfolio_snapshots(), Mock(), [])
    report = evaluator.evaluate()
    assert report.count("No closed campaigns.") == 3

    evaluator.leg_snapshots = [make_snapshot("only", TradeType.LONG, -1, -25)]
    evaluator.campaign_snapshots = closed("only")
    rankings = evaluator._get_campaign_rankings()
    for title in ("ALL CAMPAIGN RANKINGS", "LONG CAMPAIGN RANKINGS"):
        assert [campaign.campaign_id for _, campaign in rankings[title]] == ["only"] * 21
    assert rankings["SHORT CAMPAIGN RANKINGS"] == []


def test_equal_snapshot_totals_are_tied_despite_float_roundoff():
    snapshots = [
        make_snapshot("z", TradeType.LONG, 0.1, 0.1),
        make_snapshot("z", TradeType.LONG, 0.2, 0.2),
        make_snapshot("a", TradeType.LONG, 0.3, 0.3),
    ]
    evaluator = SystemEvaluator(snapshots, portfolio_snapshots(), Mock(), closed("a", "z"))
    rankings = evaluator._get_campaign_rankings()["ALL CAMPAIGN RANKINGS"]
    assert rankings[0][1].campaign_id == "a"
    assert rankings[-1][1].campaign_id == "z"
