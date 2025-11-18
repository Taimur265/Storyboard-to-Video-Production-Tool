"""Scenes API endpoints"""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pydantic import BaseModel
from typing import Optional, List
from uuid import UUID

from ..core.database import get_db
from ..models.user import User
from ..models.project import Project, Scene
from .auth import get_current_user

router = APIRouter()


class SceneCreate(BaseModel):
    project_id: str
    name: str
    description: Optional[str] = None
    location: Optional[str] = None
    time_of_day: Optional[str] = None
    mood: Optional[str] = None
    script_content: Optional[str] = None


class SceneUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    location: Optional[str] = None
    time_of_day: Optional[str] = None
    weather: Optional[str] = None
    mood: Optional[str] = None
    script_content: Optional[str] = None
    order: Optional[int] = None


class SceneResponse(BaseModel):
    id: str
    project_id: str
    name: str
    description: Optional[str]
    order: int
    location: Optional[str]
    time_of_day: Optional[str]
    mood: Optional[str]
    shot_count: int = 0

    class Config:
        from_attributes = True


@router.post("", response_model=SceneResponse)
async def create_scene(
    scene_data: SceneCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Create a new scene"""
    # Verify project ownership
    result = await db.execute(
        select(Project).where(
            Project.id == scene_data.project_id,
            Project.owner_id == current_user.id
        )
    )
    project = result.scalar_one_or_none()

    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    # Get next order
    result = await db.execute(
        select(Scene).where(Scene.project_id == scene_data.project_id)
    )
    existing_scenes = result.scalars().all()
    next_order = len(existing_scenes)

    scene = Scene(
        project_id=UUID(scene_data.project_id),
        name=scene_data.name,
        description=scene_data.description,
        order=next_order,
        location=scene_data.location,
        time_of_day=scene_data.time_of_day,
        mood=scene_data.mood,
        script_content=scene_data.script_content
    )
    db.add(scene)
    await db.commit()
    await db.refresh(scene)

    return SceneResponse(
        id=str(scene.id),
        project_id=str(scene.project_id),
        name=scene.name,
        description=scene.description,
        order=scene.order,
        location=scene.location,
        time_of_day=scene.time_of_day,
        mood=scene.mood
    )


@router.get("/project/{project_id}", response_model=List[SceneResponse])
async def list_scenes(
    project_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """List scenes for a project"""
    # Verify project ownership
    result = await db.execute(
        select(Project).where(
            Project.id == project_id,
            Project.owner_id == current_user.id
        )
    )
    if not result.scalar_one_or_none():
        raise HTTPException(status_code=404, detail="Project not found")

    result = await db.execute(
        select(Scene)
        .where(Scene.project_id == project_id)
        .order_by(Scene.order)
    )
    scenes = result.scalars().all()

    return [
        SceneResponse(
            id=str(s.id),
            project_id=str(s.project_id),
            name=s.name,
            description=s.description,
            order=s.order,
            location=s.location,
            time_of_day=s.time_of_day,
            mood=s.mood,
            shot_count=len(s.shots) if s.shots else 0
        )
        for s in scenes
    ]


@router.get("/{scene_id}", response_model=SceneResponse)
async def get_scene(
    scene_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get a specific scene"""
    result = await db.execute(select(Scene).where(Scene.id == scene_id))
    scene = result.scalar_one_or_none()

    if not scene:
        raise HTTPException(status_code=404, detail="Scene not found")

    # Verify ownership
    result = await db.execute(
        select(Project).where(
            Project.id == scene.project_id,
            Project.owner_id == current_user.id
        )
    )
    if not result.scalar_one_or_none():
        raise HTTPException(status_code=404, detail="Scene not found")

    return SceneResponse(
        id=str(scene.id),
        project_id=str(scene.project_id),
        name=scene.name,
        description=scene.description,
        order=scene.order,
        location=scene.location,
        time_of_day=scene.time_of_day,
        mood=scene.mood
    )


@router.patch("/{scene_id}", response_model=SceneResponse)
async def update_scene(
    scene_id: UUID,
    scene_data: SceneUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Update a scene"""
    result = await db.execute(select(Scene).where(Scene.id == scene_id))
    scene = result.scalar_one_or_none()

    if not scene:
        raise HTTPException(status_code=404, detail="Scene not found")

    # Verify ownership
    result = await db.execute(
        select(Project).where(
            Project.id == scene.project_id,
            Project.owner_id == current_user.id
        )
    )
    if not result.scalar_one_or_none():
        raise HTTPException(status_code=404, detail="Scene not found")

    # Update fields
    for field, value in scene_data.model_dump(exclude_unset=True).items():
        setattr(scene, field, value)

    await db.commit()
    await db.refresh(scene)

    return SceneResponse(
        id=str(scene.id),
        project_id=str(scene.project_id),
        name=scene.name,
        description=scene.description,
        order=scene.order,
        location=scene.location,
        time_of_day=scene.time_of_day,
        mood=scene.mood
    )


@router.delete("/{scene_id}")
async def delete_scene(
    scene_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Delete a scene"""
    result = await db.execute(select(Scene).where(Scene.id == scene_id))
    scene = result.scalar_one_or_none()

    if not scene:
        raise HTTPException(status_code=404, detail="Scene not found")

    # Verify ownership
    result = await db.execute(
        select(Project).where(
            Project.id == scene.project_id,
            Project.owner_id == current_user.id
        )
    )
    if not result.scalar_one_or_none():
        raise HTTPException(status_code=404, detail="Scene not found")

    await db.delete(scene)
    await db.commit()

    return {"message": "Scene deleted"}


@router.post("/{scene_id}/plan-shots")
async def plan_scene_shots(
    scene_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Auto-generate shot plan for a scene"""
    from ..engines.script_parser import ScriptParser, ParsedScene, SceneHeading, DialogueBlock
    from ..engines.shot_planner import ShotPlanningEngine

    result = await db.execute(select(Scene).where(Scene.id == scene_id))
    scene = result.scalar_one_or_none()

    if not scene:
        raise HTTPException(status_code=404, detail="Scene not found")

    # Parse scene content
    parser = ScriptParser()

    # Create a minimal parsed scene
    heading = SceneHeading(
        full_text=scene.description or "",
        int_ext="INT" if "int" in (scene.location or "").lower() else "EXT",
        location=scene.location or "UNKNOWN",
        time_of_day=scene.time_of_day or "DAY"
    )

    parsed_scene = ParsedScene(
        scene_number=scene.order + 1,
        heading=heading,
        elements=[],
        characters=scene.parsed_elements.get("characters", []) if scene.parsed_elements else [],
        dialogue_blocks=[],
        action_lines=[scene.script_content] if scene.script_content else [],
        camera_directions=scene.parsed_elements.get("camera_directions", []) if scene.parsed_elements else [],
        duration_estimate=scene.parsed_elements.get("duration_estimate", 30) if scene.parsed_elements else 30
    )

    # Plan shots
    planner = ShotPlanningEngine()
    shot_sequence = planner.plan_scene(parsed_scene)

    return {
        "scene_id": str(scene_id),
        "shot_count": len(shot_sequence.shots),
        "total_duration": shot_sequence.total_duration,
        "shots": [
            {
                "order": shot.order,
                "shot_type": shot.shot_type,
                "camera_angle": shot.camera_angle,
                "camera_movement": shot.camera_movement,
                "description": shot.description,
                "duration": shot.duration,
                "prompt": shot.prompt
            }
            for shot in shot_sequence.shots
        ]
    }
