import secrets
import string

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import RedirectResponse
from pydantic import BaseModel, HttpUrl

app = FastAPI(title="URL Shortener", version="1.0.0")

# In-memory store: short_code -> original URL.
# Note: this is cleared every time the server restarts.
urls: dict[str, str] = {}

CODE_ALPHABET = string.ascii_letters + string.digits
CODE_LENGTH = 6
MAX_GENERATION_ATTEMPTS = 10


class ShortenRequest(BaseModel):
    url: HttpUrl


class ShortenResponse(BaseModel):
    short_code: str
    short_url: str
    original_url: str


def generate_short_code() -> str:
    """Return a short code that is not already in use."""
    for _ in range(MAX_GENERATION_ATTEMPTS):
        code = "".join(secrets.choice(CODE_ALPHABET) for _ in range(CODE_LENGTH))
        if code not in urls:
            return code
    raise HTTPException(
        status_code=500,
        detail="Could not generate a unique short code, please try again.",
    )


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/shorten", response_model=ShortenResponse, status_code=201)
def shorten_url(payload: ShortenRequest, request: Request) -> ShortenResponse:
    original_url = str(payload.url)
    short_code = generate_short_code()
    urls[short_code] = original_url

    short_url = str(request.base_url).rstrip("/") + "/" + short_code
    return ShortenResponse(
        short_code=short_code,
        short_url=short_url,
        original_url=original_url,
    )


@app.get("/{short_code}")
def redirect_url(short_code: str) -> RedirectResponse:
    original_url = urls.get(short_code)
    if original_url is None:
        raise HTTPException(status_code=404, detail="Short code not found.")
    return RedirectResponse(url=original_url)
