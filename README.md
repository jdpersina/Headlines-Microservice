# Headlines Microservice

A Flask service that fetches RSS headlines for a set of topics and returns them as one JSON list, newest first.

## Setup

Requires Python 3.10 or newer.

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Running

```bash
python app.py
```

The service listens at `http://127.0.0.1:5041`.

## Topics

`GET /api/topics` returns the topic names. Each topic maps to one RSS feed:

| Topic | Source |
|---|---|
| `world_news` | NPR |
| `tech` | BBC |
| `politics` | NPR |
| `science` | BBC |
| `business` | BBC |
| `health` | NPR |
| `entertainment` | BBC |
| `us_news` | NPR |
| `gaming` | Polygon |

## Headlines

`GET /api/headlines` takes a comma-separated `topics` query parameter. The feeds are merged into one list and sorted by `published`, newest first. Headlines with no date sort last.

```bash
curl "http://127.0.0.1:5041/api/headlines?topics=tech,science"
```

Each item looks like:

```json
{
  "title": "Could hackers take control of your car?",
  "link": "https://www.bbc.co.uk/news/articles/cm98x37pn9z2o",
  "summary": "...",
  "published": "2026-12-02T00:49:42+00:00",
  "source": "BBC",
  "topic": "tech"
}
```

`published` is an ISO 8601 UTC timestamp, or `null` when the feed item has no date.

If a requested feed cannot be read, that topic is left out of the list. The other topics are still returned.

## Health

`GET /health` returns:

```json
{"status": "ok", "service": "headlines-microservice"}
```

## Errors

Errors return `{"error": "..."}`.

| Status | When |
|---|---|
| 400 | `topics` is missing or empty |
| 400 | A topic name is not in the table above |
