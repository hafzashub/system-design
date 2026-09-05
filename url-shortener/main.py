import os
import secrets
import string

import psycopg
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import RedirectResponse
from psycopg_pool import ConnectionPool
from pydantic import BaseModel, HttpUrl


app = FastAPI(
    title="URL Shortener",
    version="1.0.0",
)


# -----------------------------
# Configuration
# -----------------------------

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")

if not DATABASE_URL:
    raise RuntimeError("DATABASE_URL is not configured")


# -----------------------------
# Database connection pool
# -----------------------------

pool = ConnectionPool(
    conninfo=DATABASE_URL,
    min_size=2,
    max_size=10,
)


# -----------------------------
# Short-code configuration
# -----------------------------

CODE_ALPHABET = string.ascii_letters + string.digits
CODE_LENGTH = 6


# -----------------------------
# Request / Response models
# -----------------------------

class ShortenRequest(BaseModel):
    url: HttpUrl


class ShortenResponse(BaseModel):
    short_code: str
    short_url: str
    original_url: str


# -----------------------------
# Generate short code
# -----------------------------

def generate_short_code() -> str:
    return "".join(
        secrets.choice(CODE_ALPHABET)
        for _ in range(CODE_LENGTH)
    )


# -----------------------------
# Health check
# -----------------------------

@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


# -----------------------------
# Create short URL
# -----------------------------

@app.post(
    "/shorten",
    response_model=ShortenResponse,
    status_code=201,
)
def shorten_url(
    payload: ShortenRequest,
    request: Request,
) -> ShortenResponse:

    original_url = str(payload.url)

    for _ in range(10):

        short_code = generate_short_code()

        try:
            with pool.connection() as conn:
                with conn.cursor() as cursor:
                    cursor.execute(
                        """
                        INSERT INTO urls (short_code, original_url)
                        VALUES (%s, %s)
                        """,
                        (short_code, original_url),
                    )

            break

        except psycopg.errors.UniqueViolation:
            continue

    else:
        raise HTTPException(
            status_code=500,
            detail="Could not generate a unique short code.",
        )

    short_url = (
        str(request.base_url).rstrip("/")
        + "/"
        + short_code
    )

    return ShortenResponse(
        short_code=short_code,
        short_url=short_url,
        original_url=original_url,
    )


# -----------------------------
# Redirect
# -----------------------------

@app.get("/{short_code}")
def redirect_url(short_code: str) -> RedirectResponse:

    with pool.connection() as conn:
        with conn.cursor() as cursor:
            cursor.execute(
                """
                SELECT original_url
                FROM urls
                WHERE short_code = %s
                """,
                (short_code,),
            )

            row = cursor.fetchone()

    if row is None:
        raise HTTPException(
            status_code=404,
            detail="Short code not found.",
        )

    original_url = row[0]

    return RedirectResponse(url=original_url)