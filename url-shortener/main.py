from fastapi import FastAPI
from pydantic import BaseModel

app = FastAPI()


class URLRequest(BaseModel):
    url: str


@app.post("/shorten")
def shorten_url(request: URLRequest):
    return {
        "short_url": "http://127.0.0.1:8000/abc123"
    }