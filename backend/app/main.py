from fastapi import FastAPI

from app.api.routes import auth


app = FastAPI(title="Site Monitor")


app.include_router(auth.router, prefix="/api/auth", tags=["auth"])

@app.get("/health")
async def health():
    return {"status": "ok"}


