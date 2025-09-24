import requests
import time
import json
from bs4 import BeautifulSoup

API_BASE = "https://stardewvalleywiki.com/mediawiki/api.php"
HEADERS = {"User-Agent": "ashley-Stardew/1.0 (example@gmail.com)"}

def pages_main_nonredirects():
    """Enumerate all main-namespace pages (content only, no redirects)."""
    params = {
        "action": "query",
        "list": "allpages",
        "apnamespace": 0,              # main namespace only
        "apfilterredir": "nonredirects",
        "aplimit": "max",
        "format": "json",
    }
    while True:
        r = requests.get(API_BASE, params=params, headers=HEADERS, timeout=30)
        r.raise_for_status()
        data = r.json()
        for p in data["query"]["allpages"]:
            yield p["pageid"], p["title"]
        if "continue" in data:
            params.update(data["continue"])
        else:
            break

"""
def fetch_rendered(pageid: int):
    #Fetch rendered HTML + metadata for one page.
    r = requests.get(
        API_BASE,
        params={
            "action": "parse",
            "pageid": pageid,
            "prop": "text|sections|categories|links",
            "format": "json",
        },
        headers=HEADERS,
        timeout=30,
    )
    r.raise_for_status()
    return r.json()

"""

def fetch_rendered(pageid: int):
    r = requests.get(
        API_BASE,
        params={
            "action": "parse",
            "pageid": pageid,
            "prop": "text|sections|categories|links",
            "format": "json",
        },
        headers=HEADERS,
        timeout=30,
    )
    r.raise_for_status()
    data = r.json()
    if "error" in data:
        raise ValueError(f"API error for pageid {pageid}: {data['error']}")
    if "parse" not in data:
        raise ValueError(f"No parse key in response for pageid {pageid}: {data}")
    return data

def clean_html_to_text(html: str) -> str:
    """Convert MediaWiki-rendered HTML into readable plain text."""
    soup = BeautifulSoup(html, "html.parser")
    # remove tables, navboxes, infoboxes if you don’t want them:
    for tag in soup.find_all(["script", "style"]):
        tag.decompose()
    text = soup.get_text(separator="\n", strip=True)
    return text

def main():
    out_file = "stardew_pages.jsonl"
    with open(out_file, "w", encoding="utf-8") as f:
        for pid, title in pages_main_nonredirects():
            try:
                parsed = fetch_rendered(pid)
                page = parsed["parse"]
                html = page["text"]["*"]
                plain = clean_html_to_text(html)
                sections = page.get("sections", [])
                cats = [c.get("title") for c in page.get("categories", [])]
                url = f"https://stardewvalleywiki.com/{title.replace(' ', '_')}"
                record = {
                    "pageid": pid,
                    "title": page.get("title", title),
                    "url": url,
                    "text": plain,
                    "sections": sections,
                    "categories": cats,
                }
                f.write(json.dumps(record, ensure_ascii=False) + "\n")
                print(f"Saved {title}")
            except Exception as e:
                print(f"Error fetching {title} (id={pid}): {e}")

if __name__ == "__main__":
    main()
