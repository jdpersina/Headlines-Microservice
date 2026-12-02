from datetime import datetime, timezone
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

#
### Formatting functions
#

def to_iso_date(entry):
    parsed = entry.get("published_parsed")
    if not parsed:
        return None
    return datetime(*parsed[:6], tzinfo=timezone.utc).isoformat()

def published_or_oldest(headline):
    """
    missing dates become empty strings and sort last
    """
    return headline["published"] or ""

def fetch_topics(topics):
    """
    Parse the RSS feed for each requested topic, merge into a list
    """
    headlines = []
    failed = []
    for topic in topics:
        feed = FEEDS.get(topic)
        if not feed:
            continue
        parsed = feedparser.parse(feed["url"])
        if parsed.bozo and not parsed.entries:
            failed.append(topic)
            continue
        for entry in parsed.entries:
            headlines.append({
                "title": entry.get("title", ""),
                "link": entry.get("link", ""),
                "summary": entry.get("summary", ""),
                "published": to_iso_date(entry),
                "source": feed["source"],
                "topic": topic,
            })
    headlines.sort(key=published_or_oldest, reverse=True) #newest first
    return headlines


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
    return jsonify(fetch_topics(requested)), 200


if __name__ == "__main__":
    app.run(debug=False, port=5041)