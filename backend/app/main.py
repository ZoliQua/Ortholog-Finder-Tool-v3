from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.database import init_db
from app.api.v1 import organisms, proteins, presets, analysis, snapshots, legacy, go_terms, orthologs, network, pathways, go_analysis


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup: create tables if they don't exist
    await init_db()
    yield
    # Shutdown: cleanup if needed


app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description="A bioinformatics tool for finding evolutionarily conserved functional orthologs",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:3000", "https://orthologfindertool.com"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# API v1 routers
app.include_router(organisms.router, prefix="/api/v1/organisms", tags=["organisms"])
app.include_router(proteins.router, prefix="/api/v1/proteins", tags=["proteins"])
app.include_router(presets.router, prefix="/api/v1/presets", tags=["presets"])
app.include_router(analysis.router, prefix="/api/v1/analysis", tags=["analysis"])
app.include_router(snapshots.router, prefix="/api/v1/snapshots", tags=["snapshots"])
app.include_router(legacy.router, prefix="/api/v1/legacy", tags=["legacy"])
app.include_router(go_terms.router, prefix="/api/v1/go-terms", tags=["go-terms"])
app.include_router(orthologs.router, prefix="/api/v1/orthologs", tags=["orthologs"])
app.include_router(network.router, prefix="/api/v1/network", tags=["network"])
app.include_router(pathways.router, prefix="/api/v1/pathways", tags=["pathways"])
app.include_router(go_analysis.router, prefix="/api/v1", tags=["go-analysis"])


@app.get("/api/health")
async def health_check():
    return {"status": "ok", "version": settings.app_version}
