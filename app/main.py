import os
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from starlette.exceptions import HTTPException

from . import config
from .i18n import TEXTS, pick_language, t
from .routers import auth, chat, groups, pools, preview, users, wishlist

if len(config.JWT_SECRET) < 32:
    raise RuntimeError("Задайте JWT_SECRET длиной от 32 символов")

app = FastAPI(title="Тайный Санта API")
app.add_middleware(
    CORSMiddleware,
    allow_origins=config.CORS_ORIGINS,
    allow_methods=["*"],
    allow_headers=["Authorization", "Content-Type", "Accept-Language"],
)

for module in (auth, users, groups, wishlist, chat, pools, preview):
    app.include_router(module.router)


@app.exception_handler(HTTPException)
async def translated_error(request: Request, exc: HTTPException):
    """Ошибки отдаются на языке из Accept-Language (kk / ru / en), плюс code для фронта."""
    if isinstance(exc.detail, str) and exc.detail in TEXTS:
        lang = pick_language(request.headers.get("accept-language"))
        body = {"detail": t(exc.detail, lang), "code": exc.detail}
    else:
        body = {"detail": exc.detail}
    return JSONResponse(body, status_code=exc.status_code, headers=getattr(exc, "headers", None))


@app.get("/health")
def health():
    return {"status": "ok"}


FRONTEND_DIR = Path(os.getenv("FRONTEND_DIR", Path(__file__).resolve().parent.parent / "frontend" / "dist")).resolve()

if (FRONTEND_DIR / "index.html").is_file():
    @app.get("/{path:path}", include_in_schema=False)
    def frontend(path: str):
        """Собранный интерфейс с того же адреса: файлы из dist, остальные пути отдают index.html."""
        if path.startswith("api/"):
            raise HTTPException(404)
        file = (FRONTEND_DIR / path).resolve()
        if path and file.is_file() and FRONTEND_DIR in file.parents:
            return FileResponse(file)
        return FileResponse(FRONTEND_DIR / "index.html", headers={"Cache-Control": "no-cache"})
