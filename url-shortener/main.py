from fastapi import FastAPI
from fastapi.responses import RedirectResponse
from pydantic import BaseModel
import secrets
import string

app = FastAPI()

urls = {}


class URLRequest(BaseModel):
    url: str


@app.post("/shorten")
def shorten_url(request: URLRequest):
    characters = string.ascii_letters + string.digits
    short_code = ''.join(secrets.choice(characters) for _ in range(6))

    urls[short_code] = request.url

    short_url = f"http://127.0.0.1:8000/{short_code}"

    return {
        "short_url": short_url,
        "original_url": request.url
    }


@app.get("/{short_code}")
def redirect_url(short_code: str):
    original_url = urls[short_code]

    return RedirectResponse(url=original_url)
    