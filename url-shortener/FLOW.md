# How the URL Shortener Works

A visual walkthrough of the project for someone seeing it for the first time.
All the logic lives in a single file: [main.py](main.py).

---

## 1. The big picture

There are only three moving parts: the **client**, the **FastAPI app**, and an
**in-memory dictionary** called `urls` that acts as the "database".

```mermaid
flowchart LR
    Client([Client / Browser / curl])
    subgraph App["FastAPI app (main.py)"]
        Shorten["POST /shorten\nshorten_url()"]
        Redirect["GET /{short_code}\nredirect_url()"]
        Store[("urls = {}\nin-memory dict")]
    end

    Client -- "1. send long URL" --> Shorten
    Shorten -- "2. save code -> URL" --> Store
    Shorten -- "3. return short_url" --> Client
    Client -- "4. visit short_url" --> Redirect
    Redirect -- "5. look up code" --> Store
    Redirect -- "6. HTTP 307 redirect" --> Client
```

---

## 2. Creating a short URL — `POST /shorten`

What happens when you send a long URL to be shortened.

```mermaid
sequenceDiagram
    participant C as Client
    participant F as FastAPI (shorten_url)
    participant D as urls dict

    C->>F: POST /shorten\n{ "url": "https://example.com/long/path" }
    Note over F: Validate body against URLRequest\n(pydantic model)
    Note over F: Build alphabet = a-z A-Z 0-9
    Note over F: short_code = 6 random chars\n(secrets.choice)
    F->>D: urls[short_code] = request.url
    F-->>C: 200 OK\n{ short_url, original_url }
```

**Step by step (lines in [main.py](main.py)):**

| Line | Code | Meaning |
|------|------|---------|
| 12-13 | `class URLRequest(BaseModel): url: str` | Defines the expected JSON body: one string field `url`. |
| 18 | `characters = string.ascii_letters + string.digits` | The pool of characters a code can be made of (62 total). |
| 19 | `short_code = ''.join(secrets.choice(characters) for _ in range(6))` | Pick 6 random characters using a cryptographically secure RNG. |
| 21 | `urls[short_code] = request.url` | Store the mapping `code -> original URL`. |
| 23 | `short_url = f"http://127.0.0.1:8000/{short_code}"` | Build the full short link (host is hard-coded). |
| 25-28 | `return { ... }` | Send back the short URL and the original. |

---

## 3. Using a short URL — `GET /{short_code}`

What happens when someone opens the short link.

```mermaid
sequenceDiagram
    participant C as Client
    participant F as FastAPI (redirect_url)
    participant D as urls dict

    C->>F: GET /Ab3xYz
    F->>D: original_url = urls["Ab3xYz"]
    alt code exists
        D-->>F: "https://example.com/long/path"
        F-->>C: 307 Redirect -> original URL
        C->>C: browser follows redirect
    else code missing
        D-->>F: raises KeyError
        F-->>C: 500 Internal Server Error
    end
```

**Step by step (lines in [main.py](main.py)):**

| Line | Code | Meaning |
|------|------|---------|
| 31 | `@app.get("/{short_code}")` | Any path segment is captured as `short_code`. |
| 33 | `original_url = urls[short_code]` | Look up the stored URL. Missing key -> `KeyError` -> HTTP 500. |
| 35 | `return RedirectResponse(url=original_url)` | FastAPI sends a `307 Temporary Redirect` to that URL. |

---

## 4. The data model

`urls` is just a Python dictionary that lives in memory while the server runs.

```mermaid
flowchart TD
    subgraph urls["urls  (dict)"]
        A["\"Ab3xYz\""] --> A1["https://example.com/long/path"]
        B["\"9kLmNp\""] --> B1["https://github.com/some/repo"]
        C["\"Qw2rTy\""] --> C1["https://docs.python.org/3/"]
    end
```

- **Key** = the 6-character short code
- **Value** = the original long URL
- Restarting the server **wipes everything** (nothing is written to disk).

---

## 5. Request routing note

FastAPI matches routes in the order they are declared. `POST /shorten` and
`GET /{short_code}` do not clash because they use different HTTP methods, but
be aware that `GET /{short_code}` is a catch-all: `GET /anything` will try to
look `anything` up in the `urls` dict.

```mermaid
flowchart TD
    Req[Incoming request] --> M{Method + path}
    M -- "POST /shorten" --> S[shorten_url]
    M -- "GET /docs, /openapi.json" --> Docs[FastAPI built-in docs]
    M -- "GET /<anything else>" --> R[redirect_url]
```

---

## 6. Ideas for improvement

These are the natural next steps if you want to extend the project:

- Return **404** (not 500) when a short code is unknown.
- Check for **collisions** before saving a new code.
- Make the **base URL configurable** instead of hard-coding `127.0.0.1:8000`.
- Persist mappings to a **database** (SQLite, Redis, Postgres) so they survive restarts.
- Add **basic validation** that the submitted `url` is actually a URL.
