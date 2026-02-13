import hashlib
import logging
import time
from pathlib import Path

import undetected_chromedriver as uc

logger = logging.getLogger(__name__)

CLOUDFLARE_TITLES = [
    "just a moment",
    "один момент",
    "выполнение проверки",
    "checking your browser",
    "attention required",
]


class HttpClient:
    BASE_URL = "https://www.automobile-catalog.com"

    def __init__(self, cache_dir: Path, delay: float = 2.0, headless: bool = False):
        self._cache_dir = cache_dir
        self._cache_dir.mkdir(parents=True, exist_ok=True)
        self._delay = delay
        self._last_request_time: float = 0
        self._driver: uc.Chrome | None = None
        self._headless = headless

    def _get_driver(self) -> uc.Chrome:
        if self._driver is None:
            options = uc.ChromeOptions()
            if self._headless:
                options.add_argument("--headless=new")
            options.add_argument("--no-sandbox")
            options.add_argument("--disable-dev-shm-usage")

            self._driver = uc.Chrome(options=options, version_main=144)
            logger.info("Chrome browser started (undetected mode)")
        return self._driver

    def _is_cloudflare_page(self, html: str) -> bool:
        from bs4 import BeautifulSoup
        soup = BeautifulSoup(html, "html.parser")
        title_tag = soup.find("title")
        if title_tag:
            title = title_tag.get_text(strip=True).lower()
            for marker in CLOUDFLARE_TITLES:
                if marker in title:
                    return True
        return False

    def _wait_for_cloudflare(self, driver: uc.Chrome, timeout: int = 90) -> None:
        logger.info("Cloudflare challenge detected, waiting...")
        logger.info("If a CAPTCHA appears — please click the checkbox in the browser.")

        start = time.time()
        while time.time() - start < timeout:
            time.sleep(3)
            try:
                html = driver.page_source
                if not self._is_cloudflare_page(html):
                    logger.info("Cloudflare challenge passed!")
                    return
            except Exception:
                time.sleep(2)
                continue

        logger.warning(f"Cloudflare wait timed out after {timeout}s")

    def _cache_key(self, url: str) -> Path:
        url_hash = hashlib.md5(url.encode()).hexdigest()
        return self._cache_dir / f"{url_hash}.html"

    def _wait(self) -> None:
        elapsed = time.time() - self._last_request_time
        if elapsed < self._delay:
            time.sleep(self._delay - elapsed)

    def get(self, url: str, use_cache: bool = True) -> str:
        cache_path = self._cache_key(url)

        if use_cache and cache_path.exists():
            cached = cache_path.read_text(encoding="utf-8")
            if not self._is_cloudflare_page(cached):
                logger.debug(f"Cache hit: {url}")
                return cached
            logger.info(f"Cache has Cloudflare page, re-fetching: {url}")
            cache_path.unlink()

        self._wait()
        logger.info(f"Fetching: {url}")

        driver = self._get_driver()
        driver.get(url)
        time.sleep(5)
        self._last_request_time = time.time()

        html = driver.page_source
        if self._is_cloudflare_page(html):
            self._wait_for_cloudflare(driver, timeout=90)
            html = driver.page_source

        if use_cache and not self._is_cloudflare_page(html):
            cache_path.write_text(html, encoding="utf-8")

        return html

    def absolute_url(self, href: str) -> str:
        if href.startswith("http"):
            return href
        return f"{self.BASE_URL}/{href.lstrip('/')}"

    def close(self) -> None:
        if self._driver:
            try:
                self._driver.quit()
            except Exception:
                pass
            self._driver = None
            logger.info("Chrome browser closed")

    def __del__(self):
        self.close()
