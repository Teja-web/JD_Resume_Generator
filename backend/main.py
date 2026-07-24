from contextlib import asynccontextmanager
from fastapi import FastAPI
from database import initialize_database
from routes.resume import router as resume_router
from routes.users import router as users_router
from routes.jd import router as jd_router
@asynccontextmanager
async def lifespan(_app: FastAPI):
    initialize_database()
    yield

app = FastAPI(
    title="Backend for JD_RESUMEGENERATOR",
    version="1.0.0",
    lifespan=lifespan,
)

app.include_router(resume_router)
app.include_router(jd_router)
app.include_router(users_router)
@app.get("/")
def home():

    return {
        "message": "FastAPI Running Successfully"
    }