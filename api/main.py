"""FastAPI app assembly — CORS, route mounting."""

import os

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from api.routes import backtest, data, strategies

app = FastAPI(title="parfect-trade API", version="0.1.0")

# CORS
frontend_url = os.environ.get("FRONTEND_URL", "http://localhost:3000")
app.add_middleware(
    CORSMiddleware,
    allow_origins=[frontend_url],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount routes
app.include_router(strategies.router, prefix="/api")
app.include_router(data.router, prefix="/api")
app.include_router(backtest.router, prefix="/api")
