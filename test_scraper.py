import logging
import sys

sys.path.insert(0, ".")

from src.models.search_params import CarSearchParams
from src.scrapers.automobile_catalog import AutomobileCatalogScraper

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)


def test_search(scraper, brand, model, year=None):
    params = CarSearchParams(brand=brand, model=model, year=year)
    print(f"\n{'='*60}")
    print(f"Search: {brand} {model}" + (f" ({year})" if year else ""))
    print(f"{'='*60}\n")

    results = scraper.search(params)

    if not results:
        print("No results found!")
        return

    print(f"Found {len(results)} results:")
    for i, r in enumerate(results[:5], 1):
        print(f"  {i}. {r['title']}")
        print(f"     {r['url']}")

    print(f"\nParsing specs from first result...")
    try:
        spec = scraper.get_spec(results[0]["url"])
        print(spec)
    except Exception as e:
        print(f"Error parsing specs: {e}")


def main():
    scraper = AutomobileCatalogScraper()

    print("\n" + "="*60)
    print("TESTING UNIVERSAL SCRAPER")
    print("="*60 + "\n")

    # Test 1: Performance model with letter prefix (BMW)
    test_search(scraper, "BMW", "M135i", year=2015)
    
    # Test 2: Regular model with numbers (Audi)
    # test_search(scraper, "Audi", "A4", year=2018)
    
    # Test 3: Performance model (Mercedes AMG)
    # test_search(scraper, "Mercedes-Benz", "C63 AMG", year=2015)
    
    # Test 4: Regular Japanese car (Toyota)
    # test_search(scraper, "Toyota", "Camry", year=2020)
    
    # Test 5: Performance hatchback (VW GTI)
    # test_search(scraper, "Volkswagen", "Golf GTI", year=2019)
    
    # Test 6: Concept car (Land Rover DC100)
    test_search(scraper, "Land Rover", "DC100", year=2011)




if __name__ == "__main__":
    main()
