from datetime import datetime, timezone
import html
import re
import time
import urllib.request

import feedparser
from flask import Flask, jsonify, request

app = Flask(__name__)

FEEDS = {
    "world_news":    {"url": "https://feeds.npr.org/1004/rss.xml", "source": "NPR"},
    "tech":          {"url": "https://feeds.bbci.co.uk/news/technology/rss.xml", "source": "BBC"},
    "politics":      {"url": "https://feeds.npr.org/1014/rss.xml", "source": "NPR"},
    "science":       {"url": "https://feeds.bbci.co.uk/news/science_and_environment/rss.xml", "source": "BBC"},
    "business":      {"url": "https://feeds.bbci.co.uk/news/business/rss.xml", "source": "BBC"},
    "health":        {"url": "https://feeds.npr.org/1128/rss.xml", "source": "NPR"},
    "entertainment": {"url": "https://feeds.bbci.co.uk/news/entertainment_and_arts/rss.xml", "source": "BBC"},
    "us_news":       {"url": "https://feeds.npr.org/1003/rss.xml", "source": "NPR"},
    "gaming":        {"url": "https://www.polygon.com/rss/index.xml", "source": "Polygon"},
}

CACHE_SECONDS = 600     # reuse a feed for 10 minutes before fetching it again
FETCH_TIMEOUT = 5       # seconds to wait for a feed server before giving up
DEFAULT_LIMIT = 10
MAX_LIMIT = 100
MS_APP = "OSUCS361-HeadlinesMicroservice-1.0" # tells the server who is the client making the request

# topic -> (time fetched, list of headlines)
_cache = {}


#
### Formatting functions
#

def to_iso_date(entry):
    """
    Convert the published date of an entry to ISO format
    """
    parsed = entry.get("published_parsed")
    if not parsed:
        return None
    return datetime(*parsed[:6], tzinfo=timezone.utc).isoformat()

def strip_html(text):
    """
    Remove HTML tags and entities so summaries are plain text
    """
    no_tags = re.sub(r"<[^>]+>", " ", text or "")
    return " ".join(html.unescape(no_tags).split())

def published_or_oldest(headline):
    """
    missing dates become empty strings and sort last
    """
    return headline["published"] or ""


#
### Fetching functions
#

def download_feed(url):
    """
    Download the raw feed bytes, raising an error if the server is slow or down
    """
    req = urllib.request.Request(url, headers={"User-Agent": MS_APP})
    with urllib.request.urlopen(req, timeout=FETCH_TIMEOUT) as response:
        return response.read()

def headlines_for(topic):
    """
    Return the headlines for one topic, using the cache when fresh
    """
    cached = _cache.get(topic)
    if cached and time.time() - cached[0] < CACHE_SECONDS:
        return cached[1]

    feed = FEEDS[topic]
    try:
        parsed = feedparser.parse(download_feed(feed["url"]))
    except OSError:     # covers timeouts, DNS failures, and HTTP errors
        return None
    if parsed.bozo and not parsed.entries:
        return None

    headlines = [
        {
            "title": entry.get("title", ""),
            "link": entry.get("link", ""),
            "summary": strip_html(entry.get("summary", "")),
            "published": to_iso_date(entry),
            "source": feed["source"],
            "topic": topic,
        }
        for entry in parsed.entries
    ]
    _cache[topic] = (time.time(), headlines)
    return headlines

def collect_headlines(topics):
    """
    Fetch each requested topic and merge into one list, newest first
    """
    headlines = []
    failed = []
    for topic in topics:
        topic_headlines = headlines_for(topic)
        if topic_headlines is None:
            failed.append(topic)
        else:
            headlines.extend(topic_headlines)
    headlines.sort(key=published_or_oldest, reverse=True) #newest first
    return headlines, failed


#
### API endpoints
#

@app.get("/health")
def health():
    return jsonify({"status": "ok", "service": "headlines-microservice"}), 200


@app.get("/api/topics")
def topics():
    return jsonify(sorted(FEEDS)), 200


@app.get("/api/headlines")
def headlines():
    raw = request.args.get("topics", "")
    requested = [topic.strip() for topic in raw.split(",") if topic.strip()]
    if not requested:
        return jsonify({"error": "topics is required, for example ?topics=tech,science"}), 400
    unknown = [topic for topic in requested if topic not in FEEDS]
    if unknown:
        return jsonify({"error": f"Unknown topics: {', '.join(unknown)}"}), 400

    raw_limit = request.args.get("limit", str(DEFAULT_LIMIT))
    if not raw_limit.isdigit() or not 1 <= int(raw_limit) <= MAX_LIMIT:
        return jsonify({"error": f"limit must be a whole number from 1 to {MAX_LIMIT}"}), 400
    limit = int(raw_limit)

    results, failed = collect_headlines(requested)
    return jsonify({"headlines": results[:limit], "failed": failed}), 200


if __name__ == "__main__":
    app.run(debug=False, port=5041)
