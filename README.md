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

`GET /api/headlines` takes these query parameters:

| Parameter | Required | Description |
|---|---|---|
| `topics` | Yes | Comma-separated topic names from the table above |
| `limit` | No | How many headlines to return, 1 to 100. Defaults to 10 |

The feeds are merged into one list and sorted by `published`, newest first. Headlines with no date sort last.

```bash
curl "http://127.0.0.1:5041/api/headlines?topics=tech,science&limit=5"
```

The response looks like:

```json
{
  "failed": [],
  "headlines": [
    {
      "title": "Could hackers take control of your car?",
      "link": "https://www.bbc.co.uk/news/articles/cm98x37pn9z2o",
      "summary": "...",
      "published": "2026-12-02T00:49:42+00:00",
      "source": "BBC",
      "topic": "tech"
    }
  ],
}
```

`published` is an ISO 8601 UTC timestamp, or `null` when the feed item has no date. `summary` is plain text, with any HTML from the feed removed.

If a requested feed cannot be read, its topic is listed in `failed` and left out of `headlines`. The other topics are still returned.

### Caching

Each feed is cached in memory for 10 minutes. Requests in that window reuse the cached headlines instead of fetching the feed again. Failed fetches are not cached, so the next request tries again.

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
| 400 | `limit` is not a whole number from 1 to 100 |

## Test script

With the server running, `test_headlines_service.py` calls `/health`, `/api/topics`, and `/api/headlines?topics=tech,world_news&limit=5`. It prints each request URL, status code, and JSON response, and exits with a non-zero status if a request fails.

```bash
python test_headlines_service.py
```
