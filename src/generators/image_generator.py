import logging
import time
import os
import random
import requests
from requests.utils import quote
from pathlib import Path
from PIL import Image
from io import BytesIO

from src.models.car_spec import CarSpec
from config import STABILITY_API_KEY

logger = logging.getLogger(__name__)

class ImageGenerator:
    def __init__(self, cache_dir: Path | None = None):
        self._cache_dir = cache_dir or Path("cache")
        self._cache_dir.mkdir(parents=True, exist_ok=True)
        
        self.use_stability = bool(STABILITY_API_KEY)
        if self.use_stability:
            logger.info("Initialized with Stability AI Ultra API")
        else:
            logger.warning("STABILITY_API_KEY missing. Using Pollinations AI fallback.")

    def generate(self, spec: CarSpec, prompt_override: str | None = None) -> Image.Image:
        car_name = f"{spec.year or ''} {spec.brand} {spec.model}".strip()
        
        base_prompt = (
            f"Professional studio photograph of a {car_name}, "
            "clean white studio background, isolated on white seamless backdrop. "
            "High angle shot, elevated camera position looking down from above, bird's-eye perspective. "
            "Front three-quarter view with car rotated LEFT, front nose and headlights pointing toward left side of frame. "
            "Driver side prominently visible, showing front fender, driver door, and partial side profile. "
            "Soft diffused studio lighting, even illumination, minimal shadows, neutral tone. "
            "Clean professional automotive photography, product shot style. "
            "Photorealistic, high resolution, sharp details. "
            "No text, no watermarks, no logos, no graphics, pure car image only."
        )
        
        prompt = prompt_override or base_prompt

        if self.use_stability:
            try:
                return self._generate_stability(car_name, prompt, spec)
            except Exception as e:
                logger.error(f"Stability AI generation failed: {e}. Falling back to Pollinations.")
        
        return self._generate_pollinations(car_name, prompt, spec)

    def _generate_stability(self, car_name: str, prompt: str, spec: CarSpec) -> Image.Image:
        logger.info(f"Generating image (Stability AI Ultra) for '{car_name}'...")
        
        url = "https://api.stability.ai/v2beta/stable-image/generate/ultra"
        
        headers = {
            "authorization": f"Bearer {STABILITY_API_KEY}",
            "accept": "image/*"
        }
        
        data = {
            "prompt": prompt,
            "output_format": "webp",
            "aspect_ratio": "16:9",
        }
        
        response = requests.post(
            url,
            headers=headers,
            files={"none": ''},
            data=data,
            timeout=60
        )
        
        if response.status_code != 200:
            error_msg = f"Stability AI API returned status {response.status_code}"
            try:
                error_details = response.json()
                error_msg += f": {error_details}"
            except:
                error_msg += f": {response.text}"
            raise Exception(error_msg)
        
        image = Image.open(BytesIO(response.content)).convert("RGBA")
        return self._post_process_and_save(image, spec, "stability_ultra")

    def _generate_pollinations(self, car_name: str, prompt: str, spec: CarSpec) -> Image.Image:
        logger.info(f"Generating image (Pollinations Flux) for '{car_name}'...")
        
        enhanced_prompt = (
            f"Professional studio photograph of a {car_name}, "
            f"clean white background, isolated on white seamless backdrop. "
            f"High angle shot, elevated camera position looking down from above, bird's-eye perspective. "
            f"Front three-quarter view with car rotated LEFT, front nose and headlights pointing toward left side of frame. "
            f"Driver side prominently visible, showing front fender, driver door, and partial side profile. "
            f"Soft diffused studio lighting, even illumination, minimal shadows. "
            f"Clean professional automotive product photography. "
            f"Photorealistic, high resolution, sharp details. "
            f"No text, no watermarks, no logos."
        )
        
        width = 1024
        height = 768
        seed = random.randint(0, 1000000)
        
        encoded_prompt = quote(enhanced_prompt)
        url = f"https://image.pollinations.ai/prompt/{encoded_prompt}?width={width}&height={height}&model=flux&seed={seed}&nologo=true"

        response = requests.get(url, timeout=30)
        response.raise_for_status()
        
        image = Image.open(BytesIO(response.content)).convert("RGBA")
        return self._post_process_and_save(image, spec, "pollinations")

    def _post_process_and_save(self, image: Image.Image, spec: CarSpec, source: str) -> Image.Image:
        try:
            from rembg import remove
            logger.info("Using rembg to remove background...")
            
            no_bg = remove(image)
            
            safe_model = "".join(c if c.isalnum() or c in " _-()" else "_" for c in spec.model)
            filename = f"gen_{source}_{safe_model}_{int(time.time())}.png".replace(" ", "_")
            cache_path = self._cache_dir / filename
            no_bg.save(cache_path)
            logger.info(f"Image generated and saved to cache ({source}): {cache_path}")
            
            return no_bg
            
        except ImportError:
            logger.warning("rembg not installed. Falling back to FloodFill.")
        except Exception as e:
            logger.warning(f"rembg failed: {e}. Falling back to FloodFill.")

        from PIL import ImageDraw
        image = image.convert("RGBA")
        
        ImageDraw.floodfill(image, (0, 0), (255, 255, 255, 255), thresh=100)
        ImageDraw.floodfill(image, (0, image.height-1), (255, 255, 255, 255), thresh=100)
        ImageDraw.floodfill(image, (image.width-1, 0), (255, 255, 255, 255), thresh=100)
        ImageDraw.floodfill(image, (image.width-1, image.height-1), (255, 255, 255, 255), thresh=100)

        data = image.getdata()
        new_data = []
        threshold = 220 
        for item in data:
            if item[0] > threshold and item[1] > threshold and item[2] > threshold:
                 new_data.append((255, 255, 255, 255))
            else:
                 new_data.append(item)
        image.putdata(new_data)
        
        safe_model = "".join(c if c.isalnum() or c in " _-()" else "_" for c in spec.model)
        filename = f"gen_{source}_{safe_model}_{int(time.time())}.png".replace(" ", "_")
        cache_path = self._cache_dir / filename
        image.save(cache_path)
        logger.info(f"Image generated and saved to cache ({source}): {cache_path}")
        
        return image.convert("RGB")
