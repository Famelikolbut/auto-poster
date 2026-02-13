from abc import ABC, abstractmethod

from src.models.car_spec import CarSpec
from src.models.search_params import CarSearchParams


class ICarScraper(ABC):
    @abstractmethod
    def search(self, params: CarSearchParams) -> list[dict[str, str]]:
        ...

    @abstractmethod
    def get_spec(self, car_url: str) -> CarSpec:
        ...

    @abstractmethod
    def get_car_spec(self, params: CarSearchParams) -> CarSpec:
        ...
