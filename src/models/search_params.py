from dataclasses import dataclass
from typing import Optional


@dataclass
class CarSearchParams:
    brand: str
    model: str
    year: Optional[int] = None
