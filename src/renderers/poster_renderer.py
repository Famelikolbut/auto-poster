import logging
import os
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

from src.models.car_spec import CarSpec

logger = logging.getLogger(__name__)

# Basic color mapping for flags
FLAGS = {
    "DE": ["#000000", "#DD0000", "#FFCC00"],  # Germany
    "IT": ["#009246", "#FFFFFF", "#CE2B37"],  # Italy
    "FR": ["#002395", "#FFFFFF", "#ED2939"],  # France
    "JP": ["#FFFFFF", "#BC002D"],             # Japan
    "US": ["#B22234", "#FFFFFF", "#3C3B6E"],  # USA
    "GB": ["#012169", "#FFFFFF", "#C8102E"],  # UK
    "SE": ["#005293", "#FECB00"],             # Sweden
    "KR": ["#FFFFFF", "#CD2E3A", "#0047A0", "#000000"], # Korea (simplified)
}

class PosterRenderer:
    def __init__(self, fonts_dir: Path | None = None, output_dir: Path | None = None):
        if not fonts_dir:
            if os.name == 'nt':  # Windows
                 fonts_dir = Path(os.environ["WINDIR"]) / "Fonts"
            else:
                 fonts_dir = Path("/usr/share/fonts/truetype")

        self.fonts_dir = fonts_dir
        self.output_dir = output_dir or Path("output")
        self.output_dir.mkdir(parents=True, exist_ok=True)
        
        # Poster canvas size
        self.width = 1200
        self.height = 1800

    def _get_font(self, font_name: str, size: int) -> ImageFont.FreeTypeFont:
        try:
            candidates = [
                f"{font_name}.ttf", 
                f"{font_name}.TTF",
                f"{font_name}bd.ttf", 
                "arialbd.ttf",       
                "arial.ttf",
                "Impact.ttf",
                "impact.ttf"
            ]
            for name in candidates:
                path = self.fonts_dir / name
                if path.exists():
                    return ImageFont.truetype(str(path), size)
            
            # Fallback attempts
            return ImageFont.truetype("arial.ttf", size)
        except Exception:
            return ImageFont.load_default()

    def _draw_flag(self, draw: ImageDraw.ImageDraw, country_code: str, x: int, y: int, width: int = 50, height: int = 30):
        colors = FLAGS.get(country_code, ["#CCCCCC"])
        
        if country_code == "JP":
            draw.rectangle([x, y, x+width, y+height], fill="white", outline="#E0E0E0")
            cx, cy = x + width//2, y + height//2
            r = height // 3
            draw.ellipse([cx-r, cy-r, cx+r, cy+r], fill="#BC002D")
            return

        stripe_height = height / len(colors)
        for i, color in enumerate(colors):
            sy = y + (i * stripe_height)
            draw.rectangle([x, sy, x+width, sy+stripe_height], fill=color)

    def _draw_text_condensed(self, draw: ImageDraw.ImageDraw, poster: Image.Image, xy: tuple, text: str, font: ImageFont.FreeTypeFont, fill: str, scale_x: float = 0.8, scale_y: float = 1.0, stroke_width: int = 0) -> int:
        """
        Draws text onto a separate layer, resizes it, and pastes it back.
        Returns the height of the drawn text.
        """
        x, y = xy
        
        # Measure text size (including stroke)
        left, top, right, bottom = font.getbbox(text)
        text_w = right - left + stroke_width*2
        text_h = bottom - top + stroke_width*2
        
        # Create temp image
        temp_w = text_w + 40
        temp_h = text_h + 40
        
        txt_img = Image.new('RGBA', (temp_w, int(temp_h * 1.5)), (0,0,0,0))
        txt_draw = ImageDraw.Draw(txt_img)
        
        # Draw text
        txt_draw.text((10, 10), text, font=font, fill=fill, stroke_width=stroke_width, stroke_fill=fill)
        
        # Crop
        bbox = txt_img.getbbox()
        if not bbox:
            return 0
        txt_img = txt_img.crop(bbox)
        
        # Resize
        new_w = int(txt_img.width * scale_x)
        new_h = int(txt_img.height * scale_y)
        
        txt_resized = txt_img.resize((new_w, new_h), Image.Resampling.LANCZOS)
        
        # Paste
        poster.paste(txt_resized, (x, y), txt_resized)
        
        return new_h

    def render(self, spec: CarSpec, car_image: Image.Image) -> Path:
        # Create canvas with clearer light gray background
        poster = Image.new("RGB", (self.width, self.height), "#E0E0E0")
        draw = ImageDraw.Draw(poster)
        
        # LAYOUT CONFIG
        # Align everything to the start of the gray rectangle
        # Reduced margin to make rect wider
        content_x_start = 140 
        
        # 1. Header (Brand + Model)
        header_y_start = 120
        
        brand_str = spec.brand.upper()
        # Clean Model Name
        model_parts = spec.model.split()
        clean_model = []
        for p in model_parts:
            if p.lower() in ['coupe', 'sedan', 'convertible', 'roadster', '3gen', 'gen', 'mk1', 'mk2', 'mk3', 'phase-i', 'phase-ii', '(8s)', '(8j)', '(8n)']:
                break
            clean_model.append(p)
        model_str = " ".join(clean_model).upper()
        
        # Fonts
        # "Impact" is good base for condensed, but we will squeeze it manually too if needed
        # Or use Arial Bold and squeeze it hard
        brand_font = self._get_font("arialbd", 160) # Larger base size, we will compress width
        model_font = self._get_font("arialbd", 110)
        
        # Draw Brand (aligned to content_x_start)
        # Reduced height (scale_y=0.85) and added stroke_width=6
        brand_h = self._draw_text_condensed(
            draw, poster, (content_x_start, header_y_start), 
            brand_str, brand_font, "#555555", 
            scale_x=0.6, scale_y=0.85, stroke_width=6
        )
        
        model_y = header_y_start + brand_h + 15
        
        # Draw Model (aligned to content_x_start)
        # Using standard draw text for Model as per ref (it's wider)
        # But let's verify if user wants it squeezed too. "шрифт выбери дургой более сплюснутый вот фото" applies        # Draw Model (Black)
        draw.text((content_x_start, model_y), model_str, font=model_font, fill="#000000", stroke_width=4, stroke_fill="#000000")
        
        # 2. Main Visual Area (Gray Rectangle)
        visual_height = 900  # Taller as requested ("в высоту должен быть")
        
        # Center vertically AND move up slightly (-50)
        visual_y_start = (self.height - visual_height) // 2 - 50
        
        # Calculate Width: Total Width - (Left Margin + Right Margin)
        # Left Margin = content_x_start (180)
        # Right Margin = content_x_start (180) for symmetry
        rect_width = self.width - (content_x_start * 2)
        
        # Draw light gray rectangle (#BDBDBD) - lightened
        gray_rect = [content_x_start, visual_y_start, content_x_start + rect_width, visual_y_start + visual_height]
        draw.rectangle(gray_rect, fill="#BDBDBD") 
        
        # 3. Place Car Image
        # CROP TRANSPARENCY FIRST!
        if car_image.mode == 'RGBA':
            bbox = car_image.getbbox()
            if bbox:
                car_image = car_image.crop(bbox)
        
        # Resize Logic
        # Car width = 120% of the RECTANGLE width (leaks out)
        target_w = int(rect_width * 1.20)
        img_w, img_h = car_image.size
        
        scale = target_w / img_w
        new_w = target_w
        new_h = int(img_h * scale)
        
        # Check if height exceeds reasonable limits
        if new_h > visual_height * 1.1:
             scale = (visual_height * 1.1) / img_h
             new_w = int(img_w * scale)
             new_h = int(img_h * scale)
        
        car_resized = car_image.resize((new_w, new_h), Image.Resampling.LANCZOS)
        
        # Center horizontally relative to POSTER (or Rect? Poster is better for symmetry)
        paste_x = (self.width - new_w) // 2
        
        # Center vertically in gray rect
        paste_y = visual_y_start + (visual_height - new_h) // 2 + 50
        
        if car_resized.mode == 'RGBA':
            poster.paste(car_resized, (paste_x, paste_y), car_resized)
        else:
            poster.paste(car_resized, (paste_x, paste_y))
        
        # 4. Footer Steps
        # Footer starts relative to visual area bottom (rectangle bottom)
        # Footer starts relative to visual area bottom (rectangle bottom)
        footer_y_start = visual_y_start + visual_height + 80
        
        # Fonts for footer
        lbl_font = self._get_font("arialbd", 48)  # Large YEAR
        val_font = self._get_font("arial", 28)   
        year_val_font = self._get_font("arial", 32) # Reverted to normal size/weight
        spec_lbl_font = self._get_font("arialbd", 26)
        
        # "YEAR" Block (Aligned to content_x_start)
        # Draw Label "YEAR"
        draw.text((content_x_start, footer_y_start), "YEAR", font=lbl_font, fill="#000000", stroke_width=2, stroke_fill="#000000")
        
        # Align Year Value (digits) to RIGHT edge of "YEAR" label
        year_str = str(spec.year or "N/A")
        
        # Calculate widths
        lbl_w = lbl_font.getlength("YEAR")
        val_w = year_val_font.getlength(year_str)
        
        # Right edge of label
        lbl_right = content_x_start + lbl_w
        
        # Start X for value so it ends at lbl_right
        val_x = lbl_right - val_w
        
        draw.text((val_x, footer_y_start + 55), year_str, font=year_val_font, fill="#444444")
        
        # Specs Grid
        # Left Col moved closer to Year (was 500 -> 350)
        col1_x = 350
        
        # Right Col: Align "Top speed" flush to right edge
        rect_right = content_x_start + rect_width
        
        # Measure Top Speed Row to find start X
        ts_val = str(spec.top_speed or "N/A")
        # We use a fixed offset for value from label start
        val_offset_right = 160 # Reverted back to original as requested
        
        # Total width of Top Speed row approx = val_offset_right + width(value)
        # Because we draw label at col2_x and value at col2_x + offset
        ts_val_w = val_font.getlength(ts_val)
        
        # col2_x such that: col2_x + val_offset_right + ts_val_w = rect_right
        col2_x = rect_right - (val_offset_right + ts_val_w)
        
        row_h = 45
        
        specs_left = [
            ("Engine", spec.engine),
            ("Power", spec.power),
            ("Torque", spec.torque),
            ("Weight", spec.weight)
        ]
        
        specs_right = [
            ("0-100 km/h", spec.accel_0_100),
            ("Top speed", spec.top_speed),
        ]
        
        # Draw Vertical Separator Line between YEAR and Specs
        line_x = 300 
        line_top = footer_y_start
        # Height: max rows * row_h roughly
        line_bottom = footer_y_start + (len(specs_left) * row_h) - 10
        draw.line([line_x, line_top, line_x, line_bottom], fill="#888888", width=2)
        
        curr_y = footer_y_start
        for label, val in specs_left:
            draw.text((col1_x, curr_y), label, font=spec_lbl_font, fill="#000000")
            val_clean = str(val or "N/A")
            # Truncate long specs
            if len(val_clean) > 25: val_clean = val_clean[:22] + "..."
            draw.text((col1_x + 130, curr_y), val_clean, font=val_font, fill="#444444")
            curr_y += row_h

        curr_y = footer_y_start
        for label, val in specs_right:
            draw.text((col2_x, curr_y), label, font=spec_lbl_font, fill="#000000")
            val_clean = str(val or "N/A")
            draw.text((col2_x + val_offset_right, curr_y), val_clean, font=val_font, fill="#444444")
            curr_y += row_h

        # Flag
        country = spec.resolve_country()
        if country:
            flag_w = 60
            flag_h = 40
            # Align with right edge of CONTENT (rect)
            flag_x = content_x_start + rect_width - flag_w
            # Lower flag position (+30)
            self._draw_flag(draw, country, flag_x, curr_y + 20, width=flag_w, height=flag_h)

        # 5. BORDERS (Frame)
        # Black border around the card
        # Side thickness: let's say 15px
        # Top/Bottom thickness: 2x thicker => 30px
        
        border_color = "#000000"
        side_thick = 15
        top_bot_thick = 30
        
        # Top
        draw.rectangle([0, 0, self.width, top_bot_thick], fill=border_color)
        # Bottom
        draw.rectangle([0, self.height - top_bot_thick, self.width, self.height], fill=border_color)
        # Left
        draw.rectangle([0, 0, side_thick, self.height], fill=border_color)
        # Right
        draw.rectangle([self.width - side_thick, 0, self.width, self.height], fill=border_color)

        # Save
        safe_model = "".join(c if c.isalnum() or c in " _-()" else "_" for c in spec.model)
        filename = f"{spec.brand}_{safe_model}_{spec.year or 'unknown'}.png".replace(" ", "_").lower()
        output_path = self.output_dir / filename
        
        poster.save(output_path)
        logger.info(f"Poster saved to: {output_path}")
        return output_path
