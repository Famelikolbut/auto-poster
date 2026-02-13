from abc import ABC, abstractmethod
from pathlib import Path

from src.models.car_spec import CarSpec


class IPosterRenderer(ABC):
    @abstractmethod
    def render(self, spec: CarSpec, car_image_path: Path, output_path: Path) -> Path:
        ...
