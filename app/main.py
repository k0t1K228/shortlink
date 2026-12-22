import secrets
import string

from fastapi import Depends, FastAPI, HTTPException
from fastapi.responses import RedirectResponse
from prometheus_client import Counter
from prometheus_fastapi_instrumentator import Instrumentator
from sqlalchemy import select, text, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.config import APP_VERSION, BASE_URL
from app.db import get_session
from app.models import Link
from app.schemas import LinkCreate, LinkOut

app = FastAPI(title="shortlink")
Instrumentator().instrument(app).expose(app, include_in_schema=False)

LINKS_CREATED = Counter("shortlink_links_created_total", "Created short links")
REDIRECTS = Counter("shortlink_redirects_total", "Redirect requests", ["result"])

ALPHABET = string.ascii_letters + string.digits
CODE_LENGTH = 7


def new_code() -> str:
    return "".join(secrets.choice(ALPHABET) for _ in range(CODE_LENGTH))


def to_out(link: Link) -> LinkOut:
    return LinkOut(
        code=link.code,
        url=link.url,
        short_url=f"{BASE_URL}/{link.code}",
        hits=link.hits,
        created_at=link.created_at,
    )


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/ready")
def ready(session: Session = Depends(get_session)):
    session.execute(text("SELECT 1"))
    return {"status": "ready"}


@app.post("/api/links", response_model=LinkOut, status_code=201)
def create_link(payload: LinkCreate, session: Session = Depends(get_session)):
    for _ in range(5):
        link = Link(code=new_code(), url=str(payload.url))
        session.add(link)
        try:
            session.commit()
        except IntegrityError:
            session.rollback()
            continue
        session.refresh(link)
        LINKS_CREATED.inc()
        return to_out(link)
    raise HTTPException(status_code=500, detail="could not generate a unique code")


@app.get("/api/links/{code}", response_model=LinkOut)
def link_stats(code: str, session: Session = Depends(get_session)):
    link = session.scalar(select(Link).where(Link.code == code))
    if link is None:
        raise HTTPException(status_code=404, detail="not found")
    return to_out(link)


@app.get("/{code}")
def redirect(code: str, session: Session = Depends(get_session)):
    result = session.execute(
        update(Link)
        .where(Link.code == code)
        .values(hits=Link.hits + 1)
        .returning(Link.url)
    )
    url = result.scalar_one_or_none()
    if url is None:
        REDIRECTS.labels(result="not_found").inc()
        raise HTTPException(status_code=404, detail="not found")
    session.commit()
    REDIRECTS.labels(result="found").inc()
    return RedirectResponse(url, status_code=307)
    session.commit()
    return RedirectResponse(url, status_code=307)


@app.get("/api/version")
def version():
    return {"version": APP_VERSION}
