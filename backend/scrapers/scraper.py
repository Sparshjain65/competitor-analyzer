"""
Web Scraper — Fetches and parses competitor pages for content analysis.
Uses requests + BeautifulSoup. Respects robots.txt and rate limits.
"""

import re
import time
import json
import urllib.request
import urllib.parse
import urllib.robotparser
from html.parser import HTMLParser
from typing import Optional


# ── Minimal HTML parser (no external deps required) ──────────────────────────

class _TextExtractor(HTMLParser):
    """Strip HTML tags and extract visible text."""

    SKIP_TAGS = {"script", "style", "noscript", "head", "meta", "link"}

    def __init__(self):
        super().__init__()
        self._skip  = False
        self._depth = 0
        self.chunks: list[str] = []

    def handle_starttag(self, tag, attrs):
        if tag in self.SKIP_TAGS:
            self._skip  = True
            self._depth = 1

    def handle_endtag(self, tag):
        if self._skip:
            self._depth -= 1
            if self._depth <= 0:
                self._skip = False

    def handle_data(self, data):
        if not self._skip:
            clean = data.strip()
            if clean:
                self.chunks.append(clean)


def _extract_text(html: str) -> str:
    parser = _TextExtractor()
    parser.feed(html)
    return " ".join(parser.chunks)


def _extract_title(html: str) -> str:
    m = re.search(r"<title[^>]*>(.*?)</title>", html, re.IGNORECASE | re.DOTALL)
    return m.group(1).strip() if m else "No title found"


def _extract_meta_desc(html: str) -> str:
    m = re.search(
        r'<meta\s+name=["\']description["\']\s+content=["\'](.*?)["\']',
        html, re.IGNORECASE
    )
    return m.group(1).strip() if m else ""


def _extract_headings(html: str) -> dict:
    result: dict[str, list[str]] = {"h1": [], "h2": [], "h3": []}
    for level in ("h1", "h2", "h3"):
        for m in re.finditer(rf"<{level}[^>]*>(.*?)</{level}>", html, re.IGNORECASE | re.DOTALL):
            text = re.sub(r"<[^>]+>", "", m.group(1)).strip()
            if text:
                result[level].append(text)
    return result


def _count_words(text: str) -> int:
    return len(re.findall(r"\b\w+\b", text))


# ── Robots.txt check ─────────────────────────────────────────────────────────

_robots_cache: dict[str, urllib.robotparser.RobotFileParser] = {}

def _can_fetch(url: str, user_agent: str = "*") -> bool:
    parsed = urllib.parse.urlparse(url)
    robots_url = f"{parsed.scheme}://{parsed.netloc}/robots.txt"
    if robots_url not in _robots_cache:
        rp = urllib.robotparser.RobotFileParser()
        rp.set_url(robots_url)
        try:
            rp.read()
        except Exception:
            pass  # If robots.txt is unreachable, assume allowed
        _robots_cache[robots_url] = rp
    return _robots_cache[robots_url].can_fetch(user_agent, url)


# ── Main scrape function ──────────────────────────────────────────────────────

HEADERS = {
    "User-Agent": (
        "CompetitorAnalyzer/1.0 (+https://github.com/your-org/competitor-analyzer; "
        "research bot)"
    ),
    "Accept-Language": "en-US,en;q=0.9",
}


def scrape_url(url: str, timeout: int = 10) -> dict:
    """
    Fetch a URL and return structured content data.

    Returns a dict with keys:
      url, title, meta_description, word_count, headings,
      text_preview, internal_links, external_links, images,
      error (if any)
    """
    result: dict = {"url": url, "error": None}

    if not _can_fetch(url):
        result["error"] = "Blocked by robots.txt"
        return result

    try:
        req = urllib.request.Request(url, headers=HEADERS)
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            content_type = resp.headers.get("Content-Type", "")
            if "text/html" not in content_type:
                result["error"] = f"Non-HTML content type: {content_type}"
                return result
            html = resp.read().decode("utf-8", errors="replace")
    except Exception as e:
        result["error"] = str(e)
        return result

    text = _extract_text(html)
    headings = _extract_headings(html)

    # Internal vs external links
    parsed_base = urllib.parse.urlparse(url)
    internal, external = [], []
    for m in re.finditer(r'href=["\'](https?://[^"\']+)["\']', html):
        link = m.group(1)
        p = urllib.parse.urlparse(link)
        if p.netloc == parsed_base.netloc:
            internal.append(link)
        else:
            external.append(link)

    images = re.findall(r'<img[^>]+src=["\'](https?://[^"\']+)["\']', html)

    result.update({
        "title":            _extract_title(html),
        "meta_description": _extract_meta_desc(html),
        "word_count":       _count_words(text),
        "headings":         headings,
        "text_preview":     text[:500],
        "internal_links":   list(dict.fromkeys(internal))[:20],
        "external_links":   list(dict.fromkeys(external))[:20],
        "images":           images[:10],
    })
    return result


def scrape_multiple(urls: list[str], delay: float = 1.0) -> list[dict]:
    """Scrape multiple URLs with a polite delay between requests."""
    results = []
    for i, url in enumerate(urls):
        if i > 0:
            time.sleep(delay)
        results.append(scrape_url(url))
    return results


def analyze_scraped_content(scraped: dict) -> dict:
    """Derive SEO signals from scraped content."""
    if scraped.get("error"):
        return {"error": scraped["error"]}

    wc      = scraped.get("word_count", 0)
    h1s     = scraped.get("headings", {}).get("h1", [])
    h2s     = scraped.get("headings", {}).get("h2", [])
    desc    = scraped.get("meta_description", "")
    title   = scraped.get("title", "")

    signals = []
    score   = 0

    if wc > 2000:  signals.append("Long-form content (2000+ words)");  score += 20
    elif wc > 800: signals.append("Medium-form content (800+ words)"); score += 10
    else:          signals.append("Short content (<800 words)");        score -= 5

    if len(h1s) == 1:  signals.append("Single H1 — good structure"); score += 10
    elif len(h1s) > 1: signals.append("Multiple H1s — structure issue"); score -= 5
    else:              signals.append("Missing H1"); score -= 10

    if h2s:        signals.append(f"{len(h2s)} H2 subheadings"); score += min(15, len(h2s) * 3)

    if desc:
        dl = len(desc)
        if 120 <= dl <= 160: signals.append("Meta description optimal length"); score += 10
        else:                signals.append(f"Meta description {dl} chars (aim 120-160)"); score += 5
    else:
        signals.append("Missing meta description"); score -= 10

    if title:
        tl = len(title)
        if 50 <= tl <= 60: signals.append("Title tag optimal length"); score += 10
        else:              signals.append(f"Title tag {tl} chars (aim 50-60)"); score += 5

    return {
        "seo_score":  min(100, max(0, score + 50)),
        "word_count": wc,
        "signals":    signals,
        "title":      title,
        "h1":         h1s[0] if h1s else None,
        "h2_count":   len(h2s),
    }


# ── CLI ───────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    import sys

    if len(sys.argv) < 2:
        print("Usage: python scraper.py <url> [<url2> ...]")
        sys.exit(1)

    urls = sys.argv[1:]
    data = scrape_multiple(urls)
    for item in data:
        item["analysis"] = analyze_scraped_content(item)
    print(json.dumps(data, indent=2))
