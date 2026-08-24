from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.config import settings
from app.routers import generate, spec

app = FastAPI(
    title=settings.app_name,
    description="Takes a Swagger/OpenAPI JSON spec and generates API summaries, "
    "headers, sample request/response, and error scenarios using an LLM.",
    version="1.0.0",
)

# Wide-open CORS since this is a local dev tool with no auth in front of it.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(spec.router)
app.include_router(generate.router)


@app.get("/health", tags=["health"])
async def health():
    return {"status": "ok", "app": settings.app_name}


# Serve the minimalist static frontend at "/"
app.mount("/", StaticFiles(directory="static", html=True), name="static")


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("app.main:app", host=settings.host, port=settings.port, reload=True)
