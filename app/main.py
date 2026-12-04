from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from . import config
from .routers import auth, chat, groups, users, wishlist

if len(config.JWT_SECRET) < 32:
    raise RuntimeError("Задайте JWT_SECRET длиной от 32 символов")

app = FastAPI(title="Тайный Санта API")
app.add_middleware(
    CORSMiddleware,
    allow_origins=config.CORS_ORIGINS,
    allow_methods=["*"],
    allow_headers=["Authorization", "Content-Type"],
)

for module in (auth, users, groups, wishlist, chat):
    app.include_router(module.router)


@app.get("/health")
def health():
    return {"status": "ok"}
