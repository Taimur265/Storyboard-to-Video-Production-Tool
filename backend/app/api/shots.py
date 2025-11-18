"""Shots API endpoints"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pydantic import BaseModel
from typing import Optional, List
from uuid import UUID

from ..core.database import get_db
from ..models.user import User
from ..models.project import Project, Scene, Shot, ShotType, CameraMovement
from .auth import get_current_user

router = APIRouter()


class ShotCreate(BaseModel):
    scene_id: str
    name: str
    description: Optional[str] = None
    shot_type: str = "medium"
    camera_movement: str = "static"
    duration: float = 3.0
    action_description: Optional[str] = None
    dialogue: Optional[str] = None
    prompt: Optional[str] = None


class ShotUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    shot_type: Optional[str] = None
    camera_movement: Optional[str] = None
    duration: Optional[float] = None
    camera_angle: Optional[str] = None
    action_description: Optional[str] = None
    dialogue: Optional[str] = None
    prompt: Optional[str] = None
    negative_prompt: Optional[str] = None
    order: Optional[int] = None
    transition_type: Optional[str] = None


class ShotResponse(BaseModel):
    id: str
    scene_id: str
    name: str
    description: Optional[str]
    order: int
    shot_type: str
    camera_movement: str
    duration: float
    dialogue: Optional[str]
    prompt: Optional[str]
    generated_video_url: Optional[str]
    thumbnail_url: Optional[str]
    is_generated: bool

    class Config:
        from_attributes = True


@router.post("", response_model=ShotResponse)
async def create_shot(
    shot_data: ShotCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Create a new shot"""
    # Verify scene access
    result = await db.execute(select(Scene).where(Scene.id == shot_data.scene_id))
    scene = result.scalar_one_or_none()

    if not scene:
        raise HTTPException(status_code=404, detail="Scene not found")

    # Verify project ownership
    result = await db.execute(
        select(Project).where(
            Project.id == scene.project_id,
            Project.owner_id == current_user.id
        )
    )
    if not result.scalar_one_or_none():
        raise HTTPException(status_code=404, detail="Scene not found")

    # Get next order
    result = await db.execute(
        select(Shot).where(Shot.scene_id == shot_data.scene_id)
    )
    existing_shots = result.scalars().all()
    next_order = len(existing_shots)

    shot = Shot(
        scene_id=UUID(shot_data.scene_id),
        name=shot_data.name,
        description=shot_data.description,
        order=next_order,
        shot_type=ShotType(shot_data.shot_type),
        camera_movement=CameraMovement(shot_data.camera_movement),
        duration=shot_data.duration,
        action_description=shot_data.action_description,
        dialogue=shot_data.dialogue,
        prompt=shot_data.prompt
    )
    db.add(shot)
    await db.commit()
    await db.refresh(shot)

    return ShotResponse(
        id=str(shot.id),
        scene_id=str(shot.scene_id),
        name=shot.name,
        description=shot.description,
        order=shot.order,
        shot_type=shot.shot_type.value,
        camera_movement=shot.camera_movement.value,
        duration=shot.duration,
        dialogue=shot.dialogue,
        prompt=shot.prompt,
        generated_video_url=shot.generated_video_url,
        thumbnail_url=shot.thumbnail_url,
        is_generated=shot.is_generated
    )


@router.get("/scene/{scene_id}", response_model=List[ShotResponse])
async def list_shots(
    scene_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """List shots for a scene"""
    result = await db.execute(
        select(Shot)
        .where(Shot.scene_id == scene_id)
        .order_by(Shot.order)
    )
    shots = result.scalars().all()

    return [
        ShotResponse(
            id=str(s.id),
            scene_id=str(s.scene_id),
            name=s.name,
            description=s.description,
            order=s.order,
            shot_type=s.shot_type.value,
            camera_movement=s.camera_movement.value,
            duration=s.duration,
            dialogue=s.dialogue,
            prompt=s.prompt,
            generated_video_url=s.generated_video_url,
            thumbnail_url=s.thumbnail_url,
            is_generated=s.is_generated
        )
        for s in shots
    ]


@router.get("/{shot_id}", response_model=ShotResponse)
async def get_shot(
    shot_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get a specific shot"""
    result = await db.execute(select(Shot).where(Shot.id == shot_id))
    shot = result.scalar_one_or_none()

    if not shot:
        raise HTTPException(status_code=404, detail="Shot not found")

    return ShotResponse(
        id=str(shot.id),
        scene_id=str(shot.scene_id),
        name=shot.name,
        description=shot.description,
        order=shot.order,
        shot_type=shot.shot_type.value,
        camera_movement=shot.camera_movement.value,
        duration=shot.duration,
        dialogue=shot.dialogue,
        prompt=shot.prompt,
        generated_video_url=shot.generated_video_url,
        thumbnail_url=shot.thumbnail_url,
        is_generated=shot.is_generated
    )


@router.patch("/{shot_id}", response_model=ShotResponse)
async def update_shot(
    shot_id: UUID,
    shot_data: ShotUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Update a shot"""
    result = await db.execute(select(Shot).where(Shot.id == shot_id))
    shot = result.scalar_one_or_none()

    if not shot:
        raise HTTPException(status_code=404, detail="Shot not found")

    # Update fields
    update_data = shot_data.model_dump(exclude_unset=True)

    if "shot_type" in update_data:
        update_data["shot_type"] = ShotType(update_data["shot_type"])
    if "camera_movement" in update_data:
        update_data["camera_movement"] = CameraMovement(update_data["camera_movement"])

    for field, value in update_data.items():
        setattr(shot, field, value)

    await db.commit()
    await db.refresh(shot)

    return ShotResponse(
        id=str(shot.id),
        scene_id=str(shot.scene_id),
        name=shot.name,
        description=shot.description,
        order=shot.order,
        shot_type=shot.shot_type.value,
        camera_movement=shot.camera_movement.value,
        duration=shot.duration,
        dialogue=shot.dialogue,
        prompt=shot.prompt,
        generated_video_url=shot.generated_video_url,
        thumbnail_url=shot.thumbnail_url,
        is_generated=shot.is_generated
    )


@router.delete("/{shot_id}")
async def delete_shot(
    shot_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Delete a shot"""
    result = await db.execute(select(Shot).where(Shot.id == shot_id))
    shot = result.scalar_one_or_none()

    if not shot:
        raise HTTPException(status_code=404, detail="Shot not found")

    await db.delete(shot)
    await db.commit()

    return {"message": "Shot deleted"}


@router.post("/{shot_id}/generate-prompt")
async def generate_shot_prompt(
    shot_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Auto-generate prompt for a shot"""
    from ..engines.cinematic_processor import CinematicLanguageProcessor

    result = await db.execute(select(Shot).where(Shot.id == shot_id))
    shot = result.scalar_one_or_none()

    if not shot:
        raise HTTPException(status_code=404, detail="Shot not found")

    processor = CinematicLanguageProcessor()

    # Build base description
    base_desc = shot.action_description or shot.description or ""
    if shot.dialogue:
        base_desc += f" Character speaking: {shot.dialogue}"

    # Parse any cinematic directions
    parsed = processor.parse_direction(base_desc)

    # Generate parameters
    params = processor.to_generation_parameters(
        parsed,
        base_desc,
        shot.duration
    )

    # Update shot prompt
    shot.prompt = params.prompt
    shot.negative_prompt = params.negative_prompt
    shot.generation_params = {
        "camera_motion": params.camera_motion,
        "style_parameters": params.style_parameters
    }

    await db.commit()
    await db.refresh(shot)

    return {
        "shot_id": str(shot_id),
        "prompt": shot.prompt,
        "negative_prompt": shot.negative_prompt,
        "generation_params": shot.generation_params
    }
