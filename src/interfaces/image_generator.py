from abc import ABC, abstractmethod
from pathlib import Path

from src.models.car_spec import CarSpec


class IImageGenerator(ABC):
    @abstractmethod
    def generate(self, spec: CarSpec, output_path: Path) -> Path:
        ...
