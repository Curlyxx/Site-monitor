from fastapi import FastAPI

from app.api.routes import auth, monitors, results


app = FastAPI(title="Site Monitor")


app.include_router(auth.router, prefix="/api/auth", tags=["auth"])

app.include_router(monitors.router, prefix="/api/monitors", tags=["monitors"])

app.include_router(results.router, prefix="/api/monitors", tags=["results"])

@app.get("/health")
async def health():
    return {"status": "ok"}


