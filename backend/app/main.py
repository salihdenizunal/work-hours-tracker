from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .database import Base, engine
from .routes.annual_leaves import router as annual_leaves_router
from .routes.auth import router as auth_router
from .routes.dashboard import router as dashboard_router
from .routes.hourly_medical_leaves import router as hourly_medical_leaves_router
from .routes.medical_reports import router as medical_reports_router
from .routes.personal_leaves import router as personal_leaves_router
from .routes.records import router as records_router
from .routes.summary import router as summary_router

Base.metadata.create_all(bind=engine)

app = FastAPI(title="Working Hours Tracker")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "https://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router)
app.include_router(records_router)
app.include_router(medical_reports_router)
app.include_router(annual_leaves_router)
app.include_router(personal_leaves_router)
app.include_router(hourly_medical_leaves_router)
app.include_router(summary_router)
app.include_router(dashboard_router)


@app.get("/")
def health() -> dict[str, str]:
    return {"status": "ok"}
