import os
import time

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError

from app.api.v1.router import api_router
from app.core.logger import logger
from app.db.schema import initialize_database
from app.db.session import engine


app = FastAPI(
    title="College ERP API"
)

initialize_database()

# Register versioned API routers
app.include_router(api_router, prefix="/api/v1")


@app.get("/")
def root():
    return {
        "message": "College ERP Backend Running"
    }


@app.get("/health")
def health():
    return {
        "status": "ok"
    }


@app.get("/api/health")
def api_health():
    return {
        "status": "ok"
    }


@app.get("/db-test")
def db_test():
    with engine.connect() as connection:
        connection.execute(
            text("SELECT 1")
        )

    return {
        "database": "connected successfully"
    }


@app.middleware("http")
async def log_requests(request: Request, call_next):

    start_time = time.time()

    try:
        response = await call_next(request)
    except Exception:
        logger.exception("Unhandled error on %s %s", request.method, request.url.path)
        response = JSONResponse(status_code=500, content={"detail": "Internal server error"})

    duration = round(time.time() - start_time, 3)

    logger.info(
        f"{request.method} {request.url.path} "
        f"Status: {response.status_code} "
        f"Time: {duration}s"
    )

    return response


@app.exception_handler(IntegrityError)
async def integrity_exception_handler(request: Request, exc: IntegrityError):
    logger.warning("Database constraint conflict on %s %s", request.method, request.url.path)
    return JSONResponse(status_code=409, content={"detail": "This change conflicts with an existing or linked record"})


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    logger.warning(f"Validation error on {request.url.path}")
    return JSONResponse(
        status_code=422,
        content={
            "message": "Validation failed",
            "details": [{"loc": error["loc"], "msg": error["msg"]} for error in exc.errors()],
        },
    )

allowed_origins = os.getenv(
    "BACKEND_CORS_ORIGINS",
    "http://localhost:3000,http://127.0.0.1:3000"
).split(",")
# Add CORS middleware to allow requests from frontend origins
app.add_middleware(
    CORSMiddleware,
    allow_origins=[origin.strip() for origin in allowed_origins if origin.strip()],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
