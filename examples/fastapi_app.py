from __future__ import annotations

from typing import Annotated

from fastapi import Depends, FastAPI
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, Field

from specdeck.fastapi import mount_specdeck

security = HTTPBearer()

app = FastAPI(
    title="SpecDeck Demo API",
    description="Tiny app showing SpecDeck mounted as the docs dashboard.",
    version="0.1.0",
    docs_url=None,
    redoc_url=None,
)


class ProjectCreate(BaseModel):
    name: str = Field(examples=["SpecDeck"])
    owner: str = Field(examples=["Platform"])
    active: bool = True


class ProjectUpdate(BaseModel):
    name: str = Field(examples=["SpecDeck Pro"])
    owner: str = Field(examples=["Developer Tools"])
    active: bool = True


class ProjectPatch(BaseModel):
    name: str | None = Field(default=None, examples=["SpecDeck Labs"])
    owner: str | None = Field(default=None, examples=["API Experience"])
    active: bool | None = None


class Project(BaseModel):
    id: int
    name: str
    owner: str
    active: bool


class TokenValidation(BaseModel):
    audience: str = Field(examples=["specdeck-demo"])


@app.get("/health", tags=["meta"])
async def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/projects/{project_id}", tags=["projects"], response_model=Project)
async def get_project(project_id: int) -> Project:
    return Project(id=project_id, name="SpecDeck", owner="Platform", active=True)


@app.post("/projects", tags=["projects"], response_model=Project, status_code=201)
async def create_project(payload: ProjectCreate) -> Project:
    return Project(id=101, **payload.model_dump())


@app.put("/projects/{project_id}", tags=["projects"], response_model=Project)
async def replace_project(project_id: int, payload: ProjectUpdate) -> Project:
    return Project(id=project_id, **payload.model_dump())


@app.patch("/projects/{project_id}", tags=["projects"], response_model=Project)
async def update_project(project_id: int, payload: ProjectPatch) -> Project:
    current = {"name": "SpecDeck", "owner": "Platform", "active": True}
    current.update(payload.model_dump(exclude_none=True))
    return Project(id=project_id, **current)


@app.delete("/projects/{project_id}", tags=["projects"], status_code=204, response_model=None)
async def delete_project(project_id: int) -> None:
    return None


@app.get("/secure/profile", tags=["secure"])
async def secure_profile(
    credentials: Annotated[HTTPAuthorizationCredentials, Depends(security)],
) -> dict[str, str]:
    return {
        "subject": "demo-user",
        "token_preview": f"{credentials.credentials[:4]}...",
    }


@app.post("/secure/tokens/validate", tags=["secure"])
async def validate_token(
    payload: TokenValidation,
    credentials: Annotated[HTTPAuthorizationCredentials, Depends(security)],
) -> dict[str, str]:
    return {
        "audience": payload.audience,
        "status": "valid",
        "token_preview": f"{credentials.credentials[:4]}...",
    }


mount_specdeck(app, environment="local")
