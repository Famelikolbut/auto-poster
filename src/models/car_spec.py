from dataclasses import dataclass, field


BRAND_COUNTRY_MAP: dict[str, str] = {
    "audi": "DE", "bmw": "DE", "mercedes": "DE", "mercedes-benz": "DE",
    "porsche": "DE", "volkswagen": "DE", "opel": "DE",
    "toyota": "JP", "honda": "JP", "nissan": "JP", "mazda": "JP",
    "subaru": "JP", "mitsubishi": "JP", "lexus": "JP", "infiniti": "JP",
    "suzuki": "JP", "acura": "JP",
    "ferrari": "IT", "lamborghini": "IT", "maserati": "IT",
    "alfa romeo": "IT", "fiat": "IT", "pagani": "IT",
    "ford": "US", "chevrolet": "US", "dodge": "US", "jeep": "US",
    "cadillac": "US", "tesla": "US", "lincoln": "US", "buick": "US",
    "chrysler": "US", "gmc": "US", "ram": "US", "corvette": "US",
    "peugeot": "FR", "renault": "FR", "citroen": "FR", "bugatti": "FR",
    "volvo": "SE", "saab": "SE", "koenigsegg": "SE",
    "jaguar": "GB", "land rover": "GB", "bentley": "GB",
    "rolls-royce": "GB", "aston martin": "GB", "mclaren": "GB", "lotus": "GB",
    "hyundai": "KR", "kia": "KR", "genesis": "KR",
    "skoda": "CZ", "seat": "ES", "lada": "RU",
}


@dataclass
class CarSpec:
    brand: str = ""
    model: str = ""
    year: str = ""
    engine: str = ""
    power: str = ""
    torque: str = ""
    top_speed: str = ""
    accel_0_100: str = ""
    weight: str = ""
    body_type: str = ""
    drive: str = ""
    transmission: str = ""
    fuel_type: str = ""
    displacement: str = ""
    country_code: str = ""
    source_url: str = ""

    def resolve_country(self) -> str:
        if self.country_code:
            return self.country_code
        brand_lower = self.brand.lower().strip()
        for key, code in BRAND_COUNTRY_MAP.items():
            if key in brand_lower or brand_lower in key:
                self.country_code = code
                return code
        self.country_code = "UN"
        return "UN"

    def display_title(self) -> str:
        return f"{self.brand.upper()} {self.model.upper()}"

    def __str__(self) -> str:
        lines = [
            f"{self.brand} {self.model} ({self.year})",
            f"  Engine:    {self.engine}",
            f"  Power:     {self.power}",
            f"  Torque:    {self.torque}",
            f"  0-100:     {self.accel_0_100}",
            f"  Top speed: {self.top_speed}",
            f"  Weight:    {self.weight}",
            f"  Country:   {self.resolve_country()}",
            f"  Source:    {self.source_url}",
        ]
        return "\n".join(lines)
