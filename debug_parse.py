from bs4 import BeautifulSoup
from pathlib import Path

html = open("cache/202b782383324b097a1d960d37ec4ba8.html", "r", encoding="utf-8", errors="ignore").read()
soup = BeautifulSoup(html, "html.parser")

# Find all /model/ links and check their parent td for "m3"
for a in soup.find_all("a"):
    href = a.get("href", "")
    text = a.get_text(strip=True)
    if "/model/" not in href or not text:
        continue

    # Walk up to outer td
    for parent in a.parents:
        if parent.name != "td":
            continue
        block = parent.get_text(separator="\n").lower()
        if "m3" in block:
            print(f"LINK: {text[:50]} -> {href}")
            # Show lines with m3
            for line in block.split("\n"):
                if "m3" in line:
                    print(f"  MATCH: {line.strip()[:80]}")
            print()
            break
