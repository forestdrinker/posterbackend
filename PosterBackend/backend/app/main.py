"""
FastAPI Application Entry Point.
"""
import time
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.staticfiles import StaticFiles
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from starlette.exceptions import HTTPException as StarletteHTTPException
import os

from app.config import settings
from app.database import init_db
from app.api import api_router
from app.exceptions import AppException
from app.utils.logger import logger, request_logger


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan events."""
    logger.info("Starting application...")
    logger.info(f"Initializing database: {settings.DATABASE_URL}")
    init_db()
    logger.info("Database tables ready")
    yield
    logger.info("Shutting down application...")


app = FastAPI(
    title=settings.PROJECT_NAME,
    debug=settings.DEBUG,
    lifespan=lifespan,
    description="Faquan Material Management System API",
    version="1.0.0"
)


def error_response(code: str, message: str, status_code: int, details: dict = None):
    """Create unified error response."""
    content = {
        "success": False,
        "error": {"code": code, "message": message}
    }
    if details:
        content["error"]["details"] = details
    return JSONResponse(status_code=status_code, content=content)


@app.exception_handler(AppException)
async def app_exception_handler(request: Request, exc: AppException):
    """Handle custom application exceptions."""
    logger.warning(f"AppException: {exc.code} - {exc.message} | Path: {request.url.path}")
    return error_response(exc.code, exc.message, exc.status_code, exc.details)


@app.exception_handler(StarletteHTTPException)
async def http_exception_handler(request: Request, exc: StarletteHTTPException):
    """Handle HTTP exceptions."""
    code_map = {
        400: ("BAD_REQUEST", "Bad request"),
        401: ("UNAUTHORIZED", "Unauthorized"),
        403: ("FORBIDDEN", "Forbidden"),
        404: ("NOT_FOUND", "Resource not found"),
        405: ("METHOD_NOT_ALLOWED", "Method not allowed"),
        500: ("INTERNAL_ERROR", "Internal server error"),
    }
    code, default_message = code_map.get(exc.status_code, ("ERROR", "Request failed"))
    message = exc.detail if isinstance(exc.detail, str) else default_message
    logger.warning(f"HTTPException: {exc.status_code} | Path: {request.url.path}")
    return error_response(code, message, exc.status_code)


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    """Handle Pydantic validation errors."""
    errors = exc.errors()
    details = {
        "fields": [
            {"loc": list(err.get("loc", [])), "msg": err.get("msg", ""), "type": err.get("type", "")}
            for err in errors
        ]
    }
    logger.warning(f"ValidationError: {len(errors)} errors | Path: {request.url.path}")
    return error_response("VALIDATION_ERROR", "Validation failed", 422, details)


@app.exception_handler(Exception)
async def general_exception_handler(request: Request, exc: Exception):
    """Handle uncaught exceptions."""
    logger.error(f"Unhandled Exception: {type(exc).__name__}: {str(exc)} | Path: {request.url.path}")
    return error_response("INTERNAL_ERROR", "Internal server error", 500)


@app.middleware("http")
async def request_logging_middleware(request: Request, call_next):
    """Log all HTTP requests with timing."""
    start_time = time.time()
    client_ip = request.client.host if request.client else "unknown"
    response = await call_next(request)
    duration_ms = (time.time() - start_time) * 1000
    request_logger.info(
        f"{request.method} {request.url.path} | Status: {response.status_code} | "
        f"Duration: {duration_ms:.2f}ms | Client: {client_ip}"
    )
    return response


# Mount static files for uploads (from root-level uploads directory)
UPLOAD_DIR = "../uploads"
os.makedirs(UPLOAD_DIR, exist_ok=True)
app.mount("/uploads", StaticFiles(directory=UPLOAD_DIR), name="uploads")

# Register API routes with /api prefix
app.include_router(api_router, prefix="/api")


@app.get("/", tags=["Health"])
async def root():
    """API health check"""
    return {"success": True, "message": f"Welcome to {settings.PROJECT_NAME} API", "status": "healthy"}


@app.get("/health", tags=["Health"])
async def health_check():
    """Detailed health check"""
    return {
        "success": True,
        "data": {
            "status": "healthy",
            "project": settings.PROJECT_NAME,
            "debug": settings.DEBUG,
            "database": settings.DATABASE_URL.split("://")[0]
        }
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=True)
