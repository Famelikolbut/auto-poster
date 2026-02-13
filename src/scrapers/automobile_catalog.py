import logging
import re
from pathlib import Path

from bs4 import BeautifulSoup, Tag

from src.interfaces.scraper import ICarScraper
from src.models.car_spec import CarSpec
from src.models.search_params import CarSearchParams
from src.scrapers.http_client import HttpClient

logger = logging.getLogger(__name__)

BASE_URL = "https://www.automobile-catalog.com"


class AutomobileCatalogScraper(ICarScraper):
    def __init__(self, cache_dir: Path | None = None):
        _cache = cache_dir or Path("cache")
        self._http = HttpClient(cache_dir=_cache)

    def _find_brand_url(self, brand: str) -> str | None:
        # Try different slug formats (e.g. 'land-rover' vs 'aston_martin')
        variations = [
            brand.lower().replace(" ", "-"),                   # land-rover
            brand.lower().replace(" ", "_").replace("-", "_"), # land_rover
        ]
        
        for slug in variations:
            direct_url = f"{BASE_URL}/list-{slug}.html"
            logger.info(f"Trying direct brand URL: {direct_url}")
            
            try:
                html = self._http.get(direct_url)
                soup = BeautifulSoup(html, "html.parser")
                title = soup.find("title")
                
                # Verify page title to confirm valid brand page (not 404/redirect)
                if title and (brand.lower() in title.get_text(strip=True).lower() or 
                              slug.replace("_", " ").replace("-", " ") in title.get_text(strip=True).lower()):
                    logger.info(f"Brand page found: {direct_url}")
                    return direct_url
            except Exception:
                continue

        logger.warning("Direct URL failed, trying browse.php fallback")
        browse_url = f"{BASE_URL}/browse.php"
        html = self._http.get(browse_url)
        soup = BeautifulSoup(html, "html.parser")
        brand_lower = brand.lower()

        for link in soup.find_all("a"):
            text = link.get_text(strip=True).lower()
            href = link.get("href", "")
            if brand_lower in text and "list-" in href:
                return self._http.absolute_url(href)

        return None

    def _find_model_pages(
        self, brand_page_url: str, model: str, year: int | None = None
    ) -> list[dict[str, str]]:
        html = self._http.get(brand_page_url)
        soup = BeautifulSoup(html, "html.parser")

        model_lower = model.lower()
        model_parts = model_lower.split()
        base_model = model_parts[0] if model_parts else model_lower
        variant = " ".join(model_parts[1:]) if len(model_parts) > 1 else ""

        results: list[dict[str, str]] = []

        for link in soup.find_all("a"):
            text = link.get_text(strip=True)
            href = link.get("href", "")

            if not href or not text or "/model/" not in href:
                continue

            text_lower = text.lower()

            # Strict check: model must appear as a word (e.g. "TT" shouldn't match "Quattro")
            if re.search(r"(^|[\s\-_])" + re.escape(model_lower) + r"($|[\s\-_])", text_lower):
                if year and str(year) not in text:
                    continue
                abs_url = self._http.absolute_url(href)
                results.append({"title": text, "url": abs_url})
                continue

        # Fallback: if no direct link text matched, check the description text in td
        if not results:
            logger.info("No direct link matches, checking description text...")
            for link in soup.find_all("a"):
                href = link.get("href", "")
                if not href or "/model/" not in href:
                    continue
                
                text = link.get_text(strip=True)
                text_lower = text.lower() # Added this line to define 'text_lower' for the new logic

                # Strict check for fallback too
                if not re.search(r"(^|[\s\-_])" + re.escape(base_model) + r"($|[\s\-_])", text_lower):
                    continue

                card_td = None
                for parent_td in link.parents:
                    if parent_td.name != "td":
                        continue
                    block_text = parent_td.get_text(separator="\n").lower()
                    if "submodel" in block_text or (variant and variant in block_text):
                        card_td = parent_td
                        break

                if not card_td:
                    continue

                block_text = card_td.get_text(separator="\n").lower()

                if variant and variant not in block_text:
                    continue

                if year and str(year) not in card_td.get_text():
                    continue

                abs_url = self._http.absolute_url(href)
                title = text
                if variant:
                    for line in block_text.split("\n"):
                        if variant in line and base_model in line:
                            title = line.strip("- ").strip().title()
                            break

                results.append({"title": title, "url": abs_url})

        # Remove duplicates
        seen_urls: set[str] = set()
        unique: list[dict[str, str]] = []
        for item in results:
            if item["url"] not in seen_urls:
                seen_urls.add(item["url"])
                unique.append(item)

        return unique

    def _find_variant_links(
        self, model_page_url: str, model: str, year: int | None = None
    ) -> list[dict[str, str]]:
        html = self._http.get(model_page_url)
        soup = BeautifulSoup(html, "html.parser")

        model_lower = model.lower()
        results: list[dict[str, str]] = []
        performance_matches: list[dict[str, str]] = []
        year_matches: list[dict[str, str]] = []

        model_numbers = re.findall(r'\d+', model_lower)
        
        # Performance indicators (universal across brands)
        perf_keywords = ['m-performance', 'amg', 'rs', 'gti', 'type r', 'type-r', 
                         'sport', 'performance', 'turbo', 'supercharged']
        has_perf_indicator = any(kw in model_lower for kw in perf_keywords)
        
        for link in soup.find_all("a"):
            text = link.get_text(strip=True)
            href = link.get("href", "")

            if not href or not text:
                continue

            if "/make/" not in href and "/car/" not in href:
                continue

            text_lower = text.lower()
            has_year = year and str(year) in text

            # Try strict match first
            if re.search(r"(^|[\s\-_])" + re.escape(model_lower) + r"($|[\s\-_])", text_lower):
                if year and not has_year and str(year) not in href:
                    continue
                abs_url = self._http.absolute_url(href)
                results.append({"title": text, "url": abs_url})
                continue
            
            # Fallback: match by numbers (e.g. '135' in 'M135i')
            if model_numbers:
                for num in model_numbers:
                    if num in text_lower:
                        if year and has_year:
                            abs_url = self._http.absolute_url(href)
                            results.append({"title": text, "url": abs_url})
                            break
            
            # Collect performance variants if original model suggests performance
            if has_perf_indicator and year and has_year:
                for perf_kw in perf_keywords:
                    if perf_kw in text_lower:
                        abs_url = self._http.absolute_url(href)
                        performance_matches.append({"title": text, "url": abs_url})
                        break
            
            # Collect year-only matches as last resort
            if year and has_year and not results:
                abs_url = self._http.absolute_url(href)
                year_matches.append({"title": text, "url": abs_url})

        # Priority: specific matches > performance matches > year matches
        if not results:
            if performance_matches:
                results = performance_matches
            elif year_matches:
                results = year_matches

        seen_urls: set[str] = set()
        unique: list[dict[str, str]] = []
        for item in results:
            if item["url"] not in seen_urls:
                seen_urls.add(item["url"])
                unique.append(item)

        return unique

    def _extract_model_patterns(self, model: str) -> list[str]:
        """
        Extract search patterns from model name for flexible matching.
        Returns patterns ordered from most specific to least specific.
        E.g. 'M135i' -> ['m135i', 'm135', '135i', '135', '1-series', '1 series']
        """
        m = model.lower()
        patterns = []
        
        # 1. Exact model (most specific)
        patterns.append(m)
        
        # 2. Extract letter+number combinations (e.g. 'm135')
        letter_num = re.findall(r'[a-z]+\d+', m)
        for ln in letter_num:
            if ln != m:  # Don't duplicate exact model
                patterns.append(ln)
        
        # 3. Extract numbers with common suffixes (e.g. '135i', '135d')
        numbers = re.findall(r'\d+', m)
        for num in numbers:
            if len(num) >= 2:  # Only meaningful numbers
                patterns.append(f"{num}i")
                patterns.append(f"{num}d")
                patterns.append(num)
        
        # 4. Series patterns (least specific, last resort)
        series_match = re.search(r'[a-z]*(\d)[0-9]*', m)
        if series_match:
            series = series_match.group(1)
            patterns.append(f"{series}-series")
            patterns.append(f"{series} series")
        
        # Remove duplicates while preserving order
        seen = set()
        unique_patterns = []
        for p in patterns:
            if p not in seen:
                seen.add(p)
                unique_patterns.append(p)
        
        return unique_patterns

    def search(self, params: CarSearchParams) -> list[dict[str, str]]:
        brand_url = self._find_brand_url(params.brand)
        if not brand_url:
            logger.error(f"Brand '{params.brand}' not found")
            return []

        logger.info(f"Brand page: {brand_url}")
        
        # 1. Try direct search with exact model name
        model_pages = self._find_model_pages(brand_url, params.model, params.year)
        
        # 2. If not found, try with extracted patterns
        if not model_pages:
            patterns = self._extract_model_patterns(params.model)
            logger.info(f"Trying alternative patterns: {patterns}")
            
            for pattern in patterns:
                # For generic patterns (like '1-series'), use year filter
                use_year = params.year if ('-series' in pattern or ' series' in pattern) else None
                model_pages = self._find_model_pages(brand_url, pattern, year=use_year)
                if model_pages:
                    logger.info(f"Found using pattern: '{pattern}'")
                    break

        logger.info(f"Found {len(model_pages)} model family pages")

        all_variants: list[dict[str, str]] = []
        for page in model_pages:
            logger.info(f"Scanning model page: {page['title']}")
            variants = self._find_variant_links(page["url"], params.model, params.year)
            all_variants.extend(variants)
            
            # Early exit if we found matches
            if all_variants:
                break

        if all_variants:
            logger.info(f"Found {len(all_variants)} variant links")
            return all_variants

        logger.info("No variant links found, returning model pages")
        return model_pages

    def _extract_spec_from_text(self, text: str, spec: CarSpec) -> None:
        power_match = re.search(
            r"advertised power:\s*([\d.]+)\s*kW\s*/\s*([\d.]+)\s*hp", text
        )
        if power_match:
            spec.power = f"{power_match.group(1)} kW / {power_match.group(2)} hp"

        torque_match = re.search(
            r"torque:\s*([\d.]+)\s*Nm\s*/\s*([\d.]+)\s*lb[·\-]?ft", text
        )
        if torque_match:
            spec.torque = f"{torque_match.group(1)} Nm"

        speed_match = re.search(
            r"top speed:\s*([\d.]+)\s*km/h", text
        )
        if speed_match:
            spec.top_speed = f"{speed_match.group(1)} km/h"

        accel_match = re.search(
            r"0-\s*100\s*km/h\s*([\d.]+)\s*s", text
        )
        if accel_match:
            spec.accel_0_100 = f"{accel_match.group(1)} s"

        weight_match = re.search(
            r"(?:curb|kerb) weight:\s*([\d.]+)\s*kg", text
        )
        if weight_match:
            spec.weight = f"{weight_match.group(1)} kg"

        displacement_match = re.search(
            r"displacement:\s*([\d.]+)\s*cm3", text
        )
        if displacement_match:
            spec.displacement = f"{displacement_match.group(1)} cm³"

        if re.search(r"gasoline|petrol", text, re.IGNORECASE):
            spec.fuel_type = "Gasoline"
        elif re.search(r"diesel", text, re.IGNORECASE):
            spec.fuel_type = "Diesel"
        elif re.search(r"electric", text, re.IGNORECASE):
            spec.fuel_type = "Electric"
        elif re.search(r"hybrid", text, re.IGNORECASE):
            spec.fuel_type = "Hybrid"

        drive_match = re.search(
            r"(4x4|AWD|front[- ]wheel|rear[- ]wheel|all[- ]wheel)", text, re.IGNORECASE
        )
        if drive_match:
            spec.drive = drive_match.group(1)

        trans_match = re.search(
            r"(manual|automatic|s-tronic|dsg|tiptronic)\s*(\d+)[- ]speed",
            text, re.IGNORECASE
        )
        if trans_match:
            spec.transmission = f"{trans_match.group(1).title()} {trans_match.group(2)}-speed"

        body_match = re.search(
            r"(\d+)-door\s+([\w\s]+?)(?:\s+body|\s+type)", text, re.IGNORECASE
        )
        if body_match:
            spec.body_type = f"{body_match.group(1)}-door {body_match.group(2).strip()}"

    def get_spec(self, car_url: str) -> CarSpec:
        html = self._http.get(car_url)
        soup = BeautifulSoup(html, "html.parser")

        spec = CarSpec(source_url=car_url)

        title_tag = soup.find("title")
        if title_tag:
            title_text = title_tag.get_text(strip=True)
            title_cleaned = re.sub(
                r"\s*(full range specs|data and specifications|specifications|catalogue).*",
                "", title_text, flags=re.IGNORECASE
            ).strip()
            parts = title_cleaned.split(None, 1)
            if len(parts) >= 1:
                year_match = re.match(r"(\d{4})\s*(.*)", title_cleaned)
                if year_match:
                    spec.year = year_match.group(1)
                    rest = year_match.group(2).strip()
                    brand_model = rest.split(None, 1)
                    if len(brand_model) >= 1:
                        spec.brand = brand_model[0]
                    if len(brand_model) >= 2:
                        spec.model = brand_model[1]
                else:
                    spec.brand = parts[0]
                    if len(parts) >= 2:
                        spec.model = parts[1]

        year_from_url = re.search(r"/(\d{4})/", car_url)
        if year_from_url and not spec.year:
            spec.year = year_from_url.group(1)

        page_text = soup.get_text(separator=" ")
        self._extract_spec_from_text(page_text, spec)

        if not spec.power or not spec.torque:
            for table in soup.find_all("table"):
                for row in table.find_all("tr"):
                    cells = row.find_all(["td", "th"])
                    if len(cells) >= 2:
                        label = cells[0].get_text(strip=True).lower()
                        value = cells[1].get_text(strip=True)
                        for key, field in {
                            "power": "power", "torque": "torque",
                            "top speed": "top_speed", "0-100": "accel_0_100",
                            "weight": "weight", "engine": "engine",
                            "displacement": "displacement",
                        }.items():
                            if key in label and not getattr(spec, field, ""):
                                setattr(spec, field, value.strip())
                                break

        spec.resolve_country()
        return spec

    def get_car_spec(self, params: CarSearchParams) -> CarSpec:
        results = self.search(params)

        if not results:
            raise ValueError(
                f"No models found for {params.brand} {params.model}"
            )

        logger.info(f"Selecting: {results[0]['title']}")
        logger.info(f"URL: {results[0]['url']}")

        spec = self.get_spec(results[0]["url"])

        if not spec.brand:
            spec.brand = params.brand
        if not spec.model:
            spec.model = params.model

        return spec
