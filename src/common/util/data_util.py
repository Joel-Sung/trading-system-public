import pandas as pd
from common.types.exception import MyValueError
from common.types.sector import Sector
from common.types.ticker import Ticker
from indicator.indicator_types import Indicator


def does_df_contain_cols(df: pd.DataFrame, required_cols: list[str]) -> bool:
    for col in required_cols:
        if col not in df.columns:
            return False
    return True


def format_market_data(market_data: pd.DataFrame) -> pd.DataFrame:
    """
    The single place where raw market data is validated, converted and sorted.
    Returns a new frame sorted by datetime, the input is left untouched.
    """
    required_cols = [
        Indicator.TICKER,
        Indicator.DATETIME,
        Indicator.OPEN,
        Indicator.HIGH,
        Indicator.LOW,
        Indicator.CLOSE,
        Indicator.VOLUME,
    ]
    if not does_df_contain_cols(market_data, required_cols):
        raise MyValueError(
            "Market data is missing essential columns",
            required_cols=required_cols,
            df=market_data,
        )

    return market_data.assign(
        **{Indicator.DATETIME: pd.to_datetime(market_data[Indicator.DATETIME])}
    ).sort_values(Indicator.DATETIME, kind="stable")


def get_ticker_latest_bar(df: pd.DataFrame, ticker: str) -> pd.Series:
    if not does_df_contain_cols(df, [Indicator.TICKER, Indicator.DATETIME]):
        raise MyValueError(
            f"DataFrame must contain '{Indicator.TICKER}' and '{Indicator.DATETIME}' columns",
            df=df,
            ticker=ticker,
        )

    ticker_data = df.loc[df[Indicator.TICKER] == ticker]
    if ticker_data.empty:
        return pd.Series()

    # market data is already sorted by datetime
    return ticker_data.iloc[-1]


SECTOR_TO_ETF = {
    Sector.MARKET: Ticker.SPY,
    Sector.FINANCIALS: Ticker.XLF,
    Sector.CONSUMER_DISCRETIONARY: Ticker.XLY,
    Sector.INDUSTRIALS: Ticker.XLI,
    Sector.TRANSPORTATION: Ticker.IYT,
    Sector.TECHNOLOGY: Ticker.XLK,
    Sector.SEMICONDUCTORS: Ticker.SOXX,
    Sector.COMMUNICATION_SERVICES: Ticker.XLC,
    Sector.ENERGY: Ticker.XLE,
    Sector.MATERIALS: Ticker.XLB,
    Sector.CONSUMER_STAPLES: Ticker.XLP,
    Sector.HEALTHCARE: Ticker.XLV,
    Sector.REAL_ESTATE: Ticker.XLRE,
    Sector.UTILITIES: Ticker.XLU,
}

TICKER_TO_SECTOR = {
    # ================= Market ETF =================
    Ticker.SPY: Sector.MARKET,
    # ================= Financials =================
    Ticker.XLF: Sector.FINANCIALS,
    Ticker.BRK_B: Sector.FINANCIALS,
    Ticker.JPM: Sector.FINANCIALS,
    Ticker.V: Sector.FINANCIALS,
    Ticker.MA: Sector.FINANCIALS,
    Ticker.BAC: Sector.FINANCIALS,
    Ticker.WFC: Sector.FINANCIALS,
    Ticker.GS: Sector.FINANCIALS,
    Ticker.MS: Sector.FINANCIALS,
    Ticker.SPGI: Sector.FINANCIALS,
    Ticker.BLK: Sector.FINANCIALS,
    # ================= Consumer Discretionary =================
    Ticker.XLY: Sector.CONSUMER_DISCRETIONARY,
    Ticker.AMZN: Sector.CONSUMER_DISCRETIONARY,
    Ticker.TSLA: Sector.CONSUMER_DISCRETIONARY,
    Ticker.HD: Sector.CONSUMER_DISCRETIONARY,
    Ticker.MCD: Sector.CONSUMER_DISCRETIONARY,
    Ticker.NKE: Sector.CONSUMER_DISCRETIONARY,
    Ticker.SBUX: Sector.CONSUMER_DISCRETIONARY,
    Ticker.LOW: Sector.CONSUMER_DISCRETIONARY,
    Ticker.BKNG: Sector.CONSUMER_DISCRETIONARY,
    Ticker.TJX: Sector.CONSUMER_DISCRETIONARY,
    Ticker.F: Sector.CONSUMER_DISCRETIONARY,
    # ================= Industrials =================
    Ticker.XLI: Sector.INDUSTRIALS,
    Ticker.GE: Sector.INDUSTRIALS,
    Ticker.HON: Sector.INDUSTRIALS,
    Ticker.CAT: Sector.INDUSTRIALS,
    Ticker.RTX: Sector.INDUSTRIALS,
    Ticker.BA: Sector.INDUSTRIALS,
    Ticker.DE: Sector.INDUSTRIALS,
    Ticker.LMT: Sector.INDUSTRIALS,
    Ticker.MMM: Sector.INDUSTRIALS,
    Ticker.ETN: Sector.INDUSTRIALS,
    Ticker.ITW: Sector.INDUSTRIALS,
    # ================= Transportation =================
    Ticker.IYT: Sector.TRANSPORTATION,
    Ticker.UPS: Sector.TRANSPORTATION,
    Ticker.FDX: Sector.TRANSPORTATION,
    Ticker.UNP: Sector.TRANSPORTATION,
    Ticker.CSX: Sector.TRANSPORTATION,
    Ticker.NSC: Sector.TRANSPORTATION,
    Ticker.DAL: Sector.TRANSPORTATION,
    Ticker.LUV: Sector.TRANSPORTATION,
    Ticker.UBER: Sector.TRANSPORTATION,
    Ticker.ODFL: Sector.TRANSPORTATION,
    Ticker.JBHT: Sector.TRANSPORTATION,
    # ================= Semiconductors =================
    Ticker.SOXX: Sector.SEMICONDUCTORS,
    Ticker.AVGO: Sector.SEMICONDUCTORS,
    Ticker.NVDA: Sector.SEMICONDUCTORS,
    Ticker.MU: Sector.SEMICONDUCTORS,
    Ticker.AMD: Sector.SEMICONDUCTORS,
    Ticker.MRVL: Sector.SEMICONDUCTORS,
    Ticker.AMAT: Sector.SEMICONDUCTORS,
    Ticker.INTC: Sector.SEMICONDUCTORS,
    Ticker.MPWR: Sector.SEMICONDUCTORS,
    Ticker.KLAC: Sector.SEMICONDUCTORS,
    Ticker.TER: Sector.SEMICONDUCTORS,
    # ================= Technology =================
    Ticker.XLK: Sector.TECHNOLOGY,
    Ticker.AAPL: Sector.TECHNOLOGY,
    Ticker.MSFT: Sector.TECHNOLOGY,
    Ticker.ADBE: Sector.TECHNOLOGY,
    Ticker.CRM: Sector.TECHNOLOGY,
    Ticker.CSCO: Sector.TECHNOLOGY,
    Ticker.ORCL: Sector.TECHNOLOGY,
    Ticker.ACN: Sector.TECHNOLOGY,
    Ticker.IBM: Sector.TECHNOLOGY,
    Ticker.NOW: Sector.TECHNOLOGY,
    Ticker.TXN: Sector.TECHNOLOGY,
    # ================= Communication Services =================
    Ticker.XLC: Sector.COMMUNICATION_SERVICES,
    Ticker.GOOGL: Sector.COMMUNICATION_SERVICES,
    Ticker.META: Sector.COMMUNICATION_SERVICES,
    Ticker.NFLX: Sector.COMMUNICATION_SERVICES,
    Ticker.CMCSA: Sector.COMMUNICATION_SERVICES,
    Ticker.DIS: Sector.COMMUNICATION_SERVICES,
    Ticker.T: Sector.COMMUNICATION_SERVICES,
    Ticker.VZ: Sector.COMMUNICATION_SERVICES,
    Ticker.TMUS: Sector.COMMUNICATION_SERVICES,
    Ticker.CHTR: Sector.COMMUNICATION_SERVICES,
    Ticker.EA: Sector.COMMUNICATION_SERVICES,
    # ================= Energy =================
    Ticker.XLE: Sector.ENERGY,
    Ticker.XOM: Sector.ENERGY,
    Ticker.CVX: Sector.ENERGY,
    Ticker.COP: Sector.ENERGY,
    Ticker.EOG: Sector.ENERGY,
    Ticker.SLB: Sector.ENERGY,
    Ticker.MPC: Sector.ENERGY,
    Ticker.VLO: Sector.ENERGY,
    Ticker.PSX: Sector.ENERGY,
    Ticker.KMI: Sector.ENERGY,
    Ticker.OXY: Sector.ENERGY,
    # ================= Materials =================
    Ticker.XLB: Sector.MATERIALS,
    Ticker.XME: Sector.MATERIALS,
    Ticker.FCX: Sector.MATERIALS,
    Ticker.NEM: Sector.MATERIALS,
    Ticker.LIN: Sector.MATERIALS,
    Ticker.SHW: Sector.MATERIALS,
    Ticker.APD: Sector.MATERIALS,
    Ticker.ECL: Sector.MATERIALS,
    Ticker.DOW: Sector.MATERIALS,
    Ticker.DD: Sector.MATERIALS,
    Ticker.NUE: Sector.MATERIALS,
    Ticker.PPG: Sector.MATERIALS,
    # ================= Consumer Staples =================
    Ticker.XLP: Sector.CONSUMER_STAPLES,
    Ticker.PG: Sector.CONSUMER_STAPLES,
    Ticker.KO: Sector.CONSUMER_STAPLES,
    Ticker.PEP: Sector.CONSUMER_STAPLES,
    Ticker.WMT: Sector.CONSUMER_STAPLES,
    Ticker.COST: Sector.CONSUMER_STAPLES,
    Ticker.PM: Sector.CONSUMER_STAPLES,
    Ticker.MDLZ: Sector.CONSUMER_STAPLES,
    Ticker.CL: Sector.CONSUMER_STAPLES,
    Ticker.KMB: Sector.CONSUMER_STAPLES,
    Ticker.EL: Sector.CONSUMER_STAPLES,
    # ================= Healthcare =================
    Ticker.XLV: Sector.HEALTHCARE,
    Ticker.UNH: Sector.HEALTHCARE,
    Ticker.LLY: Sector.HEALTHCARE,
    Ticker.JNJ: Sector.HEALTHCARE,
    Ticker.MRK: Sector.HEALTHCARE,
    Ticker.ABBV: Sector.HEALTHCARE,
    Ticker.PFE: Sector.HEALTHCARE,
    Ticker.TMO: Sector.HEALTHCARE,
    Ticker.ABT: Sector.HEALTHCARE,
    Ticker.DHR: Sector.HEALTHCARE,
    Ticker.BMY: Sector.HEALTHCARE,
    # ================= Real Estate =================
    Ticker.XLRE: Sector.REAL_ESTATE,
    Ticker.PLD: Sector.REAL_ESTATE,
    Ticker.AMT: Sector.REAL_ESTATE,
    Ticker.EQIX: Sector.REAL_ESTATE,
    Ticker.PSA: Sector.REAL_ESTATE,
    Ticker.O: Sector.REAL_ESTATE,
    Ticker.SPG: Sector.REAL_ESTATE,
    Ticker.DLR: Sector.REAL_ESTATE,
    Ticker.WELL: Sector.REAL_ESTATE,
    Ticker.AVB: Sector.REAL_ESTATE,
    Ticker.EQR: Sector.REAL_ESTATE,
    # ================= Utilities =================
    Ticker.XLU: Sector.UTILITIES,
    Ticker.NEE: Sector.UTILITIES,
    Ticker.DUK: Sector.UTILITIES,
    Ticker.SO: Sector.UTILITIES,
    Ticker.D: Sector.UTILITIES,
    Ticker.AEP: Sector.UTILITIES,
    Ticker.EXC: Sector.UTILITIES,
    Ticker.SRE: Sector.UTILITIES,
    Ticker.XEL: Sector.UTILITIES,
    Ticker.PEG: Sector.UTILITIES,
    Ticker.EIX: Sector.UTILITIES,
    # ================= Bonds =================
    Ticker.TLT: Sector.BONDS,
    Ticker.IEF: Sector.BONDS,
    Ticker.SHY: Sector.BONDS,
    Ticker.TIP: Sector.BONDS,
    # ================= Currency =================
    Ticker.UUP: Sector.CURRENCY,
    Ticker.FXE: Sector.CURRENCY,
    Ticker.FXY: Sector.CURRENCY,
    Ticker.FXA: Sector.CURRENCY,
    Ticker.FXB: Sector.CURRENCY,
    Ticker.FXF: Sector.CURRENCY,
}
