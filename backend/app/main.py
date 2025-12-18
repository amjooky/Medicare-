from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from fastapi.staticfiles import StaticFiles
from sqlalchemy.exc import SQLAlchemyError
import time
import logging
from app.config import get_settings
from app.routers import (auth, users, relationships, prescriptions, alarms, alarm_instances, 
                         voice_messages, doctor, medications, device_tokens, 
                         manual_confirmations, analytics, alerts, standard_voices, admin_analytics)
from app.services.fcm_service import initialize_firebase

settings = get_settings()

# Configure logging
logging.basicConfig(
    level=settings.log_level,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Create FastAPI app
app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description="""
    VoiceCare API - A comprehensive backend for medicine reminder and voice alarm system.
    
    ## Features
    
    * **Authentication** - JWT-based auth with refresh tokens
    * **Multi-role System** - Doctor, Elder, Tutor, Admin roles
    * **Relationships** - Manage connections between elders and caregivers
    * **Prescriptions** - Doctors create and manage prescriptions
    * **Alarms** - Flexible alarm system with voice messages
    * **Alarm Instances** - Track individual alarm occurrences and acknowledgments
    * **Voice Messages** - Upload and manage audio files
    * **Audit Logs** - Complete audit trail for compliance
    
    ## Roles
    
    * **Doctor** - Creates prescriptions, manages elder treatments
    * **Elder** - Receives alarms, acknowledges medication
    * **Tutor** - Manages alarms for elders, monitors adherence
    * **Admin** - System administration
    """,
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json"
)

# CORS middleware - Comprehensive configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:8080",
        "http://127.0.0.1:8080",
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "*"
    ],
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS", "PATCH"],
    allow_headers=[
        "*",
        "Authorization",
        "Content-Type",
        "Accept",
        "Origin",
        "X-Requested-With",
        "Access-Control-Request-Method",
        "Access-Control-Request-Headers"
    ],
    expose_headers=["*"],
    max_age=3600,
)


# CORS preflight handler
@app.middleware("http")
async def add_cors_headers(request: Request, call_next):
    if request.method == "OPTIONS":
        response = JSONResponse(content={"status": "ok"})
        response.headers["Access-Control-Allow-Origin"] = "*"
        response.headers["Access-Control-Allow-Methods"] = "GET, POST, PUT, DELETE, OPTIONS, PATCH"
        response.headers["Access-Control-Allow-Headers"] = "*"
        response.headers["Access-Control-Max-Age"] = "3600"
        return response
    
    response = await call_next(request)
    response.headers["Access-Control-Allow-Origin"] = "*"
    return response


# Request logging middleware
@app.middleware("http")
async def log_requests(request: Request, call_next):
    start_time = time.time()
    
    response = await call_next(request)
    
    process_time = time.time() - start_time
    logger.info(
        f"{request.method} {request.url.path} - "
        f"Status: {response.status_code} - "
        f"Time: {process_time:.3f}s"
    )
    
    response.headers["X-Process-Time"] = str(process_time)
    return response


# Exception handlers
@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content={"detail": exc.errors(), "body": exc.body},
    )


@app.exception_handler(SQLAlchemyError)
async def sqlalchemy_exception_handler(request: Request, exc: SQLAlchemyError):
    import traceback
    error_detail = str(exc)
    error_traceback = traceback.format_exc()
    logger.error(f"Database error: {error_detail}")
    logger.error(f"Traceback: {error_traceback}")
    
    # Return detailed error in development
    if settings.debug:
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={
                "detail": "Database error occurred",
                "error": error_detail,
                "traceback": error_traceback
            },
        )
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={"detail": "Database error occurred"},
    )


# Include routers
app.include_router(auth.router, prefix="/api/v1")
app.include_router(users.router, prefix="/api/v1")
app.include_router(relationships.router, prefix="/api/v1")
app.include_router(prescriptions.router, prefix="/api/v1")
app.include_router(alarms.router, prefix="/api/v1")
app.include_router(alarm_instances.router, prefix="/api/v1")
app.include_router(voice_messages.router, prefix="/api/v1")
app.include_router(doctor.router, prefix="/api/v1")
app.include_router(medications.router, prefix="/api/v1")
app.include_router(device_tokens.router, prefix="/api/v1")
app.include_router(manual_confirmations.router, prefix="/api/v1")
app.include_router(analytics.router, prefix="/api/v1")
app.include_router(alerts.router, prefix="/api/v1")
app.include_router(standard_voices.router, prefix="/api/v1")
app.include_router(admin_analytics.router, prefix="/api/v1")

# Note: Admin dashboard is served separately by a frontend server (not via FastAPI)
# If needed in the future, you can mount static files here.


# Startup event - Initialize Firebase
@app.on_event("startup")
async def startup_event():
    """Initialize services on startup"""
    logger.info("🚀 Starting VoiceCare Backend...")
    initialize_firebase()
    logger.info("✅ Backend startup complete")


# Health check endpoints
@app.get("/health", tags=["Health"])
def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "app_name": settings.app_name,
        "version": settings.app_version,
        "environment": settings.environment
    }


@app.get("/", tags=["Root"])
def root():
    """Root endpoint"""
    return {
        "message": f"Welcome to {settings.app_name}",
        "version": settings.app_version,
        "docs": "/docs",
        "health": "/health"
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host=settings.host, port=settings.port)
