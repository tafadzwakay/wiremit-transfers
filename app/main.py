from fastapi import FastAPI,HTTPException

from app.db import get_connection

app = FastAPI( title="Wiremeit Transfers")


@app.get("/health")
def health():
    try:
         with get_connection() as conn:
              conn.execute("SELECT 1")
    except Exception:
         raise HTTPException(status_code=503, detail="Database unreachable")
    return {"status":"ok"}