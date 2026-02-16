from fastapi import FastAPI
from routers import search
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(title="AI Research Assistant API")

app.include_router(search.router, prefix="/search", tags=["Search"])


app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],  # React port
    allow_methods=["*"],
    allow_headers=["*"],
)