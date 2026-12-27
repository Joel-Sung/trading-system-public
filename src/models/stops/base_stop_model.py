from abc import ABC, abstractmethod

from portfolio.campaign import Campaign
from portfolio.leg import Leg


class BaseStopModel(ABC):
    @abstractmethod
    def _get_new_stop_price(self, current_price: float, leg: Leg) -> float:
        pass

    @abstractmethod
    def get_new_stops(self, current_price: float, campaign: Campaign) -> list[float]:
        pass

    def __str__(self):
        return ""
