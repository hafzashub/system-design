import os
import secrets
import string

import psycopg
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import RedirectResponse
from pydantic import BaseModel, HttpUrl


app = FastAPI(title="URL Shortener", version="1.0.0")


# -----------------------------
# Configuration
# -----------------------------

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")

if not DATABASE_URL:
    raise RuntimeError("DATABASE_URL is not configured")




# -----------------------------
# Short-code configuration
# -----------------------------

CODE_ALPHABET = string.ascii_letters + string.digits
CODE_LENGTH = 6



# -----------------------------
# Database connection
# -----------------------------

def get_db_connection():
    return psycopg.connect(DATABASE_URL)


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
            conn = get_db_connection()

            with conn.cursor() as cursor:
                cursor.execute(
                    """
                    INSERT INTO urls (short_code, original_url)
                    VALUES (%s, %s)
                    """,
                    (short_code, original_url),
                )

            conn.commit()
            conn.close()

            break

        except psycopg.errors.UniqueViolation:
            conn.rollback()
            conn.close()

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

    conn = get_db_connection()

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

    conn.close()

    if row is None:
        raise HTTPException(
            status_code=404,
            detail="Short code not found.",
        )

    original_url = row[0]

    return RedirectResponse(url=original_url)