from pathlib import Path
from bs4 import BeautifulSoup
import re

cache_dir = Path("cache")
bmw_file = None

# Find latest file with BMW title
files = sorted(cache_dir.glob("*.html"), key=lambda f: f.stat().st_mtime, reverse=True)

for f in files:
    try:
        html = f.read_text(encoding="utf-8", errors="ignore")
        if "<title>BMW specifications catalogue" in html:
            bmw_file = f
            print(f"Found BMW file: {f.name}")
            break
    except:
        continue

if bmw_file:
    soup = BeautifulSoup(html, "html.parser")
    
    print("\n--- Looking for E90 link ---")
    # Find specific E90 link where we saw M3 before
    link = soup.find("a", href=re.compile("3-series_e90_e91"))
    if link:
        print(f"LINK: {link}")
        
        # Check parent TR
        parent_tr = link.find_parent("tr")
        if parent_tr:
            print("\nPARENT TR TEXT:")
            print(parent_tr.get_text(separator=" ", strip=True)[:500])
            
            print("\nPARENT TR HTML snippets:")
            print(str(parent_tr)[:500])
            
            if "m3" in parent_tr.get_text().lower():
                print("\n!!! TR CONTAINS M3 !!!")
            else:
                print("\n!!! TR DOES NOT CONTAIN M3 !!!")
        
        # Check parent TD again
        parent_td = link.find_parent("td")
        if parent_td:
             print("\nPARENT TD TEXT:")
             print(parent_td.get_text(separator=" ", strip=True))
    else:
        print("E90 link not found")
else:
    print("BMW file not found")
