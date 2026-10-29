from fastapi import FastAPI

app = FastAPI(title="Site Monitor")

@app.get("/health")
async def health():
    return {"status": "ok"}