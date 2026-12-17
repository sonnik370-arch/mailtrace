import os
from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import uvicorn

load_dotenv()

from database import engine, Base
from routers import analyze, reports, trace_link, cases

# Optional routers if present in your project
try:
    from routers import auth, audit
    HAS_EXTRA_ROUTERS = True
except ImportError:
    HAS_EXTRA_ROUTERS = False

Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="MailTrace Cyber Forensics Portal",
    description="Government of Tamil Nadu Cyber Forensics Email Analysis & Active Trace Backend",
    version="2.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://localhost:5173",
        "http://127.0.0.1:3000",
        "http://127.0.0.1:5173"
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(analyze.router)
app.include_router(reports.router)
app.include_router(trace_link.router)
app.include_router(cases.router)

if HAS_EXTRA_ROUTERS:
    app.include_router(auth.router)
    app.include_router(audit.router)

@app.get("/")
def root():
    return {
        "status": "online",
        "service": "MailTrace Cyber Forensics Backend",
        "cases_endpoint": "/api/cases",
        "docs": "/docs"
    }

if __name__ == "__main__":
    port = int(os.getenv("PORT", 5000))
    uvicorn.run("main:app", host="0.0.0.0", port=port, reload=True)