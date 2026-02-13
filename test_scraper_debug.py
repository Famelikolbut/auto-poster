import sys
from src.scrapers.automobile_catalog import AutomobileCatalogScraper
from src.models.search_params import CarSearchParams
from pathlib import Path

scraper = AutomobileCatalogScraper(cache_dir=Path("cache"))

params = CarSearchParams(
    brand="BMW",
    model="M135i",
    year=2015
)

results = scraper.search(params)

print(f"\nFound {len(results)} results:")
for r in results:
    print(f"  - {r['title']}")
    print(f"    {r['url']}")
