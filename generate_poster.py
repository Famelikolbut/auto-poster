import os
import argparse
import logging
import sys
from pathlib import Path

# Add project root to sys.path
sys.path.insert(0, str(Path(__file__).resolve().parent))

from src.models.search_params import CarSearchParams
from src.scrapers.automobile_catalog import AutomobileCatalogScraper
from src.generators.image_generator import ImageGenerator
from src.renderers.poster_renderer import PosterRenderer
from config import OUTPUT_DIR, FONTS_DIR, CACHE_DIR

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    handlers=[
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)

def main():
    parser = argparse.ArgumentParser(description="Generate Auto Poster")
    parser.add_argument("query", type=str, help="Car name to search (e.g. 'Audi TT RS 2017')")
    parser.add_argument("--year", type=int, help="Specific year", default=None)
    parser.add_argument("--prompt", type=str, help="Custom image prompt", default=None)
    
    args = parser.parse_args()

    # 1. Parse Query
    full_name = args.query.strip()
    
    # Simple heuristic to extract year if provided in query string
    # (e.g. "Audi TT RS 2017" -> 2017, "Audi TT RS")
    year = args.year
    if not year:
        parts = full_name.split()
        if parts[-1].isdigit() and len(parts[-1]) == 4:
            year = int(parts[-1])
            full_name = " ".join(parts[:-1])
    
    # Split brand and model
    parts = full_name.split(None, 1)
    if len(parts) < 2:
        logger.error("Please provide at least Brand and Model (e.g. 'BMW M3')")
        return
        
    brand = parts[0]
    model = parts[1]

    logger.info(f"Starting process for: {brand} {model} ({year or 'Any Year'})")

    # 2. Scrape Data
    scraper = AutomobileCatalogScraper(cache_dir=CACHE_DIR)
    try:
        if year:
            params = CarSearchParams(brand=brand, model=model, year=year)
        else:
            params = CarSearchParams(brand=brand, model=model)
            
        logger.info("Searching for car specs...")
        spec = scraper.get_car_spec(params)
        logger.info(f"Found specs: {spec}")
        
    except ValueError as e:
        logger.error(f"Search failed: {e}")
        return
    except Exception as e:
        logger.error(f"Unexpected error during scraping: {e}")
        return

    # 3. Generate Image
    generator = ImageGenerator(cache_dir=CACHE_DIR)
    try:
        logger.info("Generating image...")
        image = generator.generate(spec, prompt_override=args.prompt)
    except Exception as e:
        logger.error(f"Image generation failed: {e}")
        return

    # 4. Render Poster
    renderer = PosterRenderer(fonts_dir=FONTS_DIR, output_dir=OUTPUT_DIR)
    try:
        logger.info("Rendering final poster...")
        output_path = renderer.render(spec, image)
        logger.info(f"SUCCESS! Poster saved to: {output_path}")
        
        # Open the image automatically on Windows
        if sys.platform == "win32":
            os.startfile(output_path)
            
    except Exception as e:
        logger.error(f"Rendering failed: {e}")

if __name__ == "__main__":
    main()
