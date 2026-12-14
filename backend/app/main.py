from fastapi import FastAPI

from app.api.routes import auth, monitors


app = FastAPI(title="Site Monitor")


app.include_router(auth.router, prefix="/api/auth", tags=["auth"])

app.include_router(monitors.router, prefix="/api/monitors", tags=["monitors"])

@app.get("/health")
async def health():
    return {"status": "ok"}


