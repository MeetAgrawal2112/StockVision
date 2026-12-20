import os
import uvicorn

if __name__ == "__main__":
    host = os.getenv("HOST", "0.0.0.0")
    port = int(os.getenv("PORT", "8000"))
    reload = os.getenv("DEBUG", "true").lower() == "true"
    print(f"Starting StockVision FastAPI backend at http://{host}:{port}")
    uvicorn.run("main:app", host=host, port=port, reload=reload)
