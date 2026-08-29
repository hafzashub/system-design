# URL Shortener

A minimal URL shortening service built with [FastAPI](https://fastapi.tiangolo.com/). It exposes an endpoint to create short codes for long URLs and redirects visitors from a short code back to the original URL.

## Features

- `POST /shorten` — generate a 6-character short code for a URL
- `GET /{short_code}` — redirect to the original URL
- In-memory storage (no database)

## Requirements

- Python 3.9+
- fastapi
- uvicorn
- pydantic

## Setup

```bash
# create and activate a virtual environment
python -m venv venv
venv\Scripts\activate        # Windows
# source venv/bin/activate   # macOS / Linux

# install dependencies
pip install fastapi uvicorn pydantic
```

> `requirements.txt` is currently empty. To pin the dependencies, run
> `pip freeze > requirements.txt` after installing.

## Running

```bash
uvicorn main:app --reload
```

The API is served at `http://127.0.0.1:8000`. Interactive docs are available at `http://127.0.0.1:8000/docs`.

## Usage

### Shorten a URL

```bash
curl -X POST http://127.0.0.1:8000/shorten \
  -H "Content-Type: application/json" \
  -d '{"url": "https://example.com/some/very/long/path"}'
```

Response:

```json
{
  "short_url": "http://127.0.0.1:8000/Ab3xYz",
  "original_url": "https://example.com/some/very/long/path"
}
```

### Follow a short URL

```bash
curl -L http://127.0.0.1:8000/Ab3xYz
```

Returns a `307` redirect to the original URL.

## Notes & limitations

- **In-memory only:** shortened URLs are lost when the server restarts.
- **No collision check:** a newly generated code could (very rarely) overwrite an existing one.
- **Unknown codes raise an error:** requesting a short code that does not exist results in a `KeyError` / `500` rather than a `404`.
- Not intended for production use as-is.

## Project structure

```
url-shortener/
├── main.py          # FastAPI application
├── requirements.txt # dependency list (empty — see Setup)
└── README.md
```
