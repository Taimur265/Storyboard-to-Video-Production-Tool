"""Generation API endpoints"""
from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pydantic import BaseModel
from typing import Optional, List
from uuid import UUID
from datetime import datetime

from ..core.database import get_db
from ..models.user import User
from ..models.project import Shot
from ..models.generation import GenerationJob, GenerationResult, JobStatus, GenerationType
from .auth import get_current_user

router = APIRouter()


class GenerationRequest(BaseModel):
    shot_id: str
    prompt: Optional[str] = None
    negative_prompt: Optional[str] = None
    parameters: Optional[dict] = None


class BatchGenerationRequest(BaseModel):
    shot_ids: List[str]
    parameters: Optional[dict] = None


class GenerationJobResponse(BaseModel):
    id: str
    shot_id: str
    status: str
    progress: int
    created_at: str
    generated_url: Optional[str] = None

    class Config:
        from_attributes = True


@router.post("/shot", response_model=GenerationJobResponse)
async def generate_shot(
    request: GenerationRequest,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Generate video for a shot"""
    # Get shot
    result = await db.execute(select(Shot).where(Shot.id == request.shot_id))
    shot = result.scalar_one_or_none()

    if not shot:
        raise HTTPException(status_code=404, detail="Shot not found")

    # Create generation job
    job = GenerationJob(
        shot_id=UUID(request.shot_id),
        user_id=current_user.id,
        generation_type=GenerationType.VIDEO,
        prompt=request.prompt or shot.prompt or "",
        negative_prompt=request.negative_prompt or shot.negative_prompt,
        parameters=request.parameters or shot.generation_params or {}
    )
    db.add(job)
    await db.commit()
    await db.refresh(job)

    # Queue background task
    background_tasks.add_task(process_generation, str(job.id))

    return GenerationJobResponse(
        id=str(job.id),
        shot_id=str(job.shot_id),
        status=job.status.value,
        progress=job.progress,
        created_at=job.created_at.isoformat()
    )


@router.post("/batch", response_model=List[GenerationJobResponse])
async def generate_batch(
    request: BatchGenerationRequest,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Generate video for multiple shots"""
    jobs = []

    for shot_id in request.shot_ids:
        result = await db.execute(select(Shot).where(Shot.id == shot_id))
        shot = result.scalar_one_or_none()

        if not shot:
            continue

        job = GenerationJob(
            shot_id=UUID(shot_id),
            user_id=current_user.id,
            generation_type=GenerationType.VIDEO,
            prompt=shot.prompt or "",
            negative_prompt=shot.negative_prompt,
            parameters=request.parameters or shot.generation_params or {}
        )
        db.add(job)
        jobs.append(job)

    await db.commit()

    # Queue background tasks
    for job in jobs:
        await db.refresh(job)
        background_tasks.add_task(process_generation, str(job.id))

    return [
        GenerationJobResponse(
            id=str(job.id),
            shot_id=str(job.shot_id),
            status=job.status.value,
            progress=job.progress,
            created_at=job.created_at.isoformat()
        )
        for job in jobs
    ]


@router.get("/job/{job_id}", response_model=GenerationJobResponse)
async def get_job_status(
    job_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get generation job status"""
    result = await db.execute(
        select(GenerationJob).where(
            GenerationJob.id == job_id,
            GenerationJob.user_id == current_user.id
        )
    )
    job = result.scalar_one_or_none()

    if not job:
        raise HTTPException(status_code=404, detail="Job not found")

    # Get generated URL if completed
    generated_url = None
    if job.status == JobStatus.COMPLETED:
        result = await db.execute(
            select(GenerationResult)
            .where(GenerationResult.job_id == job_id)
            .order_by(GenerationResult.created_at.desc())
        )
        gen_result = result.scalar_one_or_none()
        if gen_result:
            generated_url = gen_result.file_path

    return GenerationJobResponse(
        id=str(job.id),
        shot_id=str(job.shot_id),
        status=job.status.value,
        progress=job.progress,
        created_at=job.created_at.isoformat(),
        generated_url=generated_url
    )


@router.get("/jobs", response_model=List[GenerationJobResponse])
async def list_jobs(
    status: Optional[str] = None,
    limit: int = 50,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """List generation jobs"""
    query = select(GenerationJob).where(
        GenerationJob.user_id == current_user.id
    )

    if status:
        query = query.where(GenerationJob.status == JobStatus(status))

    query = query.order_by(GenerationJob.created_at.desc()).limit(limit)

    result = await db.execute(query)
    jobs = result.scalars().all()

    return [
        GenerationJobResponse(
            id=str(job.id),
            shot_id=str(job.shot_id),
            status=job.status.value,
            progress=job.progress,
            created_at=job.created_at.isoformat()
        )
        for job in jobs
    ]


@router.post("/job/{job_id}/cancel")
async def cancel_job(
    job_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Cancel a generation job"""
    result = await db.execute(
        select(GenerationJob).where(
            GenerationJob.id == job_id,
            GenerationJob.user_id == current_user.id
        )
    )
    job = result.scalar_one_or_none()

    if not job:
        raise HTTPException(status_code=404, detail="Job not found")

    if job.status in [JobStatus.COMPLETED, JobStatus.FAILED, JobStatus.CANCELLED]:
        raise HTTPException(status_code=400, detail="Job cannot be cancelled")

    job.status = JobStatus.CANCELLED
    await db.commit()

    return {"message": "Job cancelled"}


@router.post("/shot/{shot_id}/audio")
async def generate_audio(
    shot_id: UUID,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Generate audio for a shot"""
    result = await db.execute(select(Shot).where(Shot.id == shot_id))
    shot = result.scalar_one_or_none()

    if not shot:
        raise HTTPException(status_code=404, detail="Shot not found")

    # Create audio generation job
    job = GenerationJob(
        shot_id=shot_id,
        user_id=current_user.id,
        generation_type=GenerationType.AUDIO,
        prompt=shot.dialogue or shot.action_description or "",
        parameters={"duration": shot.duration}
    )
    db.add(job)
    await db.commit()
    await db.refresh(job)

    background_tasks.add_task(process_audio_generation, str(job.id))

    return GenerationJobResponse(
        id=str(job.id),
        shot_id=str(job.shot_id),
        status=job.status.value,
        progress=job.progress,
        created_at=job.created_at.isoformat()
    )


# Background task functions
async def process_generation(job_id: str):
    """Process video generation job"""
    from ..core.database import AsyncSessionLocal

    async with AsyncSessionLocal() as db:
        result = await db.execute(
            select(GenerationJob).where(GenerationJob.id == job_id)
        )
        job = result.scalar_one_or_none()

        if not job:
            return

        try:
            # Update status
            job.status = JobStatus.PROCESSING
            job.started_at = datetime.utcnow()
            await db.commit()

            # Simulate generation process
            # In production, this would call VEO API
            import asyncio
            for i in range(10):
                job.progress = (i + 1) * 10
                job.current_step = f"Generating frame {i+1}/10"
                await db.commit()
                await asyncio.sleep(0.5)

            # Create result
            result = GenerationResult(
                job_id=job.id,
                file_path=f"/outputs/{job.shot_id}_generated.mp4",
                duration=3.0,
                quality_score=0.85
            )
            db.add(result)

            # Update shot
            shot_result = await db.execute(
                select(Shot).where(Shot.id == job.shot_id)
            )
            shot = shot_result.scalar_one_or_none()
            if shot:
                shot.generated_video_url = result.file_path
                shot.is_generated = True

            # Complete job
            job.status = JobStatus.COMPLETED
            job.completed_at = datetime.utcnow()
            job.progress = 100

            await db.commit()

        except Exception as e:
            job.status = JobStatus.FAILED
            job.error_message = str(e)
            await db.commit()


async def process_audio_generation(job_id: str):
    """Process audio generation job"""
    from ..core.database import AsyncSessionLocal

    async with AsyncSessionLocal() as db:
        result = await db.execute(
            select(GenerationJob).where(GenerationJob.id == job_id)
        )
        job = result.scalar_one_or_none()

        if not job:
            return

        try:
            job.status = JobStatus.PROCESSING
            job.started_at = datetime.utcnow()
            await db.commit()

            # Simulate audio generation
            import asyncio
            await asyncio.sleep(2)

            # Create result
            result = GenerationResult(
                job_id=job.id,
                file_path=f"/outputs/{job.shot_id}_audio.wav",
                duration=job.parameters.get("duration", 3.0)
            )
            db.add(result)

            # Update shot
            shot_result = await db.execute(
                select(Shot).where(Shot.id == job.shot_id)
            )
            shot = shot_result.scalar_one_or_none()
            if shot:
                shot.generated_audio_url = result.file_path

            job.status = JobStatus.COMPLETED
            job.completed_at = datetime.utcnow()
            job.progress = 100

            await db.commit()

        except Exception as e:
            job.status = JobStatus.FAILED
            job.error_message = str(e)
            await db.commit()
