import logging
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.db.engine import get_db
from app.auth.cognito import CurrentUser, get_current_user
from app.auth.users import get_or_create_user
from app.models.models import WorkflowRun, WorkflowStatus
from app.schemas.schemas import WorkflowStartRequest, WorkflowOut
from app.agents.graph import run_workflow

logger = logging.getLogger(__name__)
router = APIRouter()


@router.post("/workflows", response_model=WorkflowOut, status_code=201)
async def start_workflow(
    body: WorkflowStartRequest,
    current_user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> WorkflowRun:
    user = await get_or_create_user(db, current_user)
    run = WorkflowRun(
        project_id=body.project_id,
        user_id=user.id,
        user_request=body.user_request,
        status=WorkflowStatus.pending,
    )
    db.add(run)
    await db.commit()
    await db.refresh(run)

    # Run workflow asynchronously (background task in production via Step Functions)
    # For demo, run inline and update status
    try:
        result = await run_workflow(
            run_id=run.id,
            project_id=body.project_id,
            user_request=body.user_request,
            db=db,
        )
        run.status = WorkflowStatus.completed
        run.result_s3_key = result.get("report_s3_key", "")
        run.state_snapshot = result
    except Exception as exc:
        logger.exception("Workflow %s failed", run.id)
        run.status = WorkflowStatus.failed
        run.error_message = str(exc)

    await db.commit()
    await db.refresh(run)
    return run


@router.get("/workflows/{run_id}", response_model=WorkflowOut)
async def get_workflow(
    run_id: str,
    current_user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> WorkflowRun:
    result = await db.execute(select(WorkflowRun).where(WorkflowRun.id == run_id))
    run = result.scalar_one_or_none()
    if not run:
        raise HTTPException(status_code=404, detail="Workflow run not found")
    return run


@router.get("/projects/{project_id}/workflows", response_model=list[WorkflowOut])
async def list_workflows(
    project_id: str,
    current_user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> list[WorkflowRun]:
    result = await db.execute(
        select(WorkflowRun)
        .where(WorkflowRun.project_id == project_id)
        .order_by(WorkflowRun.started_at.desc())
        .limit(20)
    )
    return list(result.scalars().all())
