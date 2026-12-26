import logging
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.db.engine import get_db
from app.auth.cognito import CurrentUser, get_current_user
from app.models.models import Project, ProjectMember, User, AuditEvent, ProjectRole
from app.schemas.schemas import ProjectCreate, ProjectUpdate, ProjectOut

logger = logging.getLogger(__name__)
router = APIRouter()


async def _get_or_create_user(db: AsyncSession, current_user: CurrentUser) -> User:
    result = await db.execute(select(User).where(User.cognito_sub == current_user.sub))
    user = result.scalar_one_or_none()
    if not user:
        user = User(cognito_sub=current_user.sub, email=current_user.email, name=current_user.name)
        db.add(user)
        await db.commit()
        await db.refresh(user)
    return user


async def _require_project_access(
    project_id: str, user: User, db: AsyncSession, min_role: ProjectRole = ProjectRole.viewer
) -> Project:
    result = await db.execute(select(Project).where(Project.id == project_id))
    project = result.scalar_one_or_none()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    if project.owner_id == user.id:
        return project

    member_result = await db.execute(
        select(ProjectMember).where(
            ProjectMember.project_id == project_id,
            ProjectMember.user_id == user.id,
        )
    )
    if not member_result.scalar_one_or_none():
        raise HTTPException(status_code=403, detail="Access denied")
    return project


@router.post("/projects", response_model=ProjectOut, status_code=status.HTTP_201_CREATED)
async def create_project(
    body: ProjectCreate,
    current_user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> Project:
    user = await _get_or_create_user(db, current_user)
    project = Project(name=body.name, description=body.description, owner_id=user.id)
    db.add(project)
    await db.flush()
    # Add owner as member
    db.add(ProjectMember(project_id=project.id, user_id=user.id, role=ProjectRole.owner))
    db.add(AuditEvent(user_id=user.id, project_id=project.id, action="project.created"))
    await db.commit()
    await db.refresh(project)
    return project


@router.get("/projects", response_model=list[ProjectOut])
async def list_projects(
    current_user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> list[Project]:
    user = await _get_or_create_user(db, current_user)
    result = await db.execute(
        select(Project).join(
            ProjectMember,
            (ProjectMember.project_id == Project.id) & (ProjectMember.user_id == user.id),
        )
    )
    return list(result.scalars().all())


@router.get("/projects/{project_id}", response_model=ProjectOut)
async def get_project(
    project_id: str,
    current_user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> Project:
    user = await _get_or_create_user(db, current_user)
    return await _require_project_access(project_id, user, db)


@router.patch("/projects/{project_id}", response_model=ProjectOut)
async def update_project(
    project_id: str,
    body: ProjectUpdate,
    current_user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> Project:
    user = await _get_or_create_user(db, current_user)
    project = await _require_project_access(project_id, user, db, ProjectRole.owner)
    if body.name is not None:
        project.name = body.name
    if body.description is not None:
        project.description = body.description
    await db.commit()
    await db.refresh(project)
    return project


@router.delete("/projects/{project_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_project(
    project_id: str,
    current_user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> None:
    user = await _get_or_create_user(db, current_user)
    project = await _require_project_access(project_id, user, db, ProjectRole.owner)
    await db.delete(project)
    db.add(AuditEvent(user_id=user.id, project_id=project_id, action="project.deleted"))
    await db.commit()
