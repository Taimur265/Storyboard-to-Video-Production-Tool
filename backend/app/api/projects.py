"""Projects API endpoints"""
from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File, Form
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pydantic import BaseModel
from typing import Optional, List
from uuid import UUID
import aiofiles
import os

from ..core.database import get_db
from ..core.config import settings
from ..models.user import User
from ..models.project import Project, ProjectStatus, Asset, AssetType
from ..engines.script_parser import ScriptParser
from .auth import get_current_user

router = APIRouter()


# Pydantic models
class ProjectCreate(BaseModel):
    name: str
    description: Optional[str] = None
    genre: Optional[str] = None
    aspect_ratio: str = "16:9"


class ProjectUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    status: Optional[str] = None
    genre: Optional[str] = None
    color_palette: Optional[dict] = None
    lighting_style: Optional[str] = None
    era_setting: Optional[str] = None
    aspect_ratio: Optional[str] = None


class ProjectResponse(BaseModel):
    id: str
    name: str
    description: Optional[str]
    status: str
    genre: Optional[str]
    aspect_ratio: str
    created_at: str
    updated_at: str

    class Config:
        from_attributes = True


class ScriptImportResponse(BaseModel):
    project_id: str
    title: str
    author: str
    scene_count: int
    character_count: int
    total_pages: int


@router.post("", response_model=ProjectResponse)
async def create_project(
    project_data: ProjectCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Create a new project"""
    project = Project(
        name=project_data.name,
        description=project_data.description,
        owner_id=current_user.id,
        genre=project_data.genre,
        aspect_ratio=project_data.aspect_ratio
    )
    db.add(project)
    await db.commit()
    await db.refresh(project)

    return ProjectResponse(
        id=str(project.id),
        name=project.name,
        description=project.description,
        status=project.status.value,
        genre=project.genre,
        aspect_ratio=project.aspect_ratio,
        created_at=project.created_at.isoformat(),
        updated_at=project.updated_at.isoformat()
    )


@router.get("", response_model=List[ProjectResponse])
async def list_projects(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """List user's projects"""
    result = await db.execute(
        select(Project)
        .where(Project.owner_id == current_user.id)
        .order_by(Project.updated_at.desc())
    )
    projects = result.scalars().all()

    return [
        ProjectResponse(
            id=str(p.id),
            name=p.name,
            description=p.description,
            status=p.status.value,
            genre=p.genre,
            aspect_ratio=p.aspect_ratio,
            created_at=p.created_at.isoformat(),
            updated_at=p.updated_at.isoformat()
        )
        for p in projects
    ]


@router.get("/{project_id}", response_model=ProjectResponse)
async def get_project(
    project_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get a specific project"""
    result = await db.execute(
        select(Project).where(
            Project.id == project_id,
            Project.owner_id == current_user.id
        )
    )
    project = result.scalar_one_or_none()

    if not project:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Project not found"
        )

    return ProjectResponse(
        id=str(project.id),
        name=project.name,
        description=project.description,
        status=project.status.value,
        genre=project.genre,
        aspect_ratio=project.aspect_ratio,
        created_at=project.created_at.isoformat(),
        updated_at=project.updated_at.isoformat()
    )


@router.patch("/{project_id}", response_model=ProjectResponse)
async def update_project(
    project_id: UUID,
    project_data: ProjectUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Update a project"""
    result = await db.execute(
        select(Project).where(
            Project.id == project_id,
            Project.owner_id == current_user.id
        )
    )
    project = result.scalar_one_or_none()

    if not project:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Project not found"
        )

    # Update fields
    if project_data.name is not None:
        project.name = project_data.name
    if project_data.description is not None:
        project.description = project_data.description
    if project_data.status is not None:
        project.status = ProjectStatus(project_data.status)
    if project_data.genre is not None:
        project.genre = project_data.genre
    if project_data.color_palette is not None:
        project.color_palette = project_data.color_palette
    if project_data.lighting_style is not None:
        project.lighting_style = project_data.lighting_style
    if project_data.era_setting is not None:
        project.era_setting = project_data.era_setting
    if project_data.aspect_ratio is not None:
        project.aspect_ratio = project_data.aspect_ratio

    await db.commit()
    await db.refresh(project)

    return ProjectResponse(
        id=str(project.id),
        name=project.name,
        description=project.description,
        status=project.status.value,
        genre=project.genre,
        aspect_ratio=project.aspect_ratio,
        created_at=project.created_at.isoformat(),
        updated_at=project.updated_at.isoformat()
    )


@router.delete("/{project_id}")
async def delete_project(
    project_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Delete a project"""
    result = await db.execute(
        select(Project).where(
            Project.id == project_id,
            Project.owner_id == current_user.id
        )
    )
    project = result.scalar_one_or_none()

    if not project:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Project not found"
        )

    await db.delete(project)
    await db.commit()

    return {"message": "Project deleted"}


@router.post("/{project_id}/import-script", response_model=ScriptImportResponse)
async def import_script(
    project_id: UUID,
    file: UploadFile = File(...),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Import a screenplay file"""
    # Verify project ownership
    result = await db.execute(
        select(Project).where(
            Project.id == project_id,
            Project.owner_id == current_user.id
        )
    )
    project = result.scalar_one_or_none()

    if not project:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Project not found"
        )

    # Save uploaded file
    file_ext = os.path.splitext(file.filename)[1].lower()
    file_path = os.path.join(settings.UPLOAD_DIR, f"{project_id}_script{file_ext}")

    async with aiofiles.open(file_path, 'wb') as f:
        content = await file.read()
        await f.write(content)

    # Determine format
    format_map = {
        '.fountain': 'fountain',
        '.fdx': 'final_draft',
        '.pdf': 'pdf',
        '.txt': 'fountain'
    }
    format_type = format_map.get(file_ext, 'fountain')

    # Parse script
    parser = ScriptParser()
    parsed_script = parser.parse_bytes(content, format_type)

    # Create asset record
    asset = Asset(
        project_id=project_id,
        name=file.filename,
        asset_type=AssetType.SCRIPT,
        file_path=file_path,
        file_size=len(content),
        mime_type=file.content_type,
        metadata={
            "title": parsed_script.title,
            "author": parsed_script.author,
            "scenes": len(parsed_script.scenes),
            "characters": parsed_script.characters
        }
    )
    db.add(asset)

    # Create scenes from parsed script
    from ..models.project import Scene, Shot

    for i, parsed_scene in enumerate(parsed_script.scenes):
        scene = Scene(
            project_id=project_id,
            name=f"Scene {parsed_scene.scene_number}",
            description=parsed_scene.heading.full_text,
            order=i,
            location=parsed_scene.heading.location,
            time_of_day=parsed_scene.heading.time_of_day,
            script_content="\n".join(
                [e.content for e in parsed_scene.elements]
            ),
            parsed_elements={
                "characters": parsed_scene.characters,
                "dialogue_count": len(parsed_scene.dialogue_blocks),
                "action_count": len(parsed_scene.action_lines),
                "camera_directions": parsed_scene.camera_directions,
                "duration_estimate": parsed_scene.duration_estimate
            }
        )
        db.add(scene)

    await db.commit()

    return ScriptImportResponse(
        project_id=str(project_id),
        title=parsed_script.title,
        author=parsed_script.author,
        scene_count=len(parsed_script.scenes),
        character_count=len(parsed_script.characters),
        total_pages=parsed_script.total_pages
    )


@router.post("/{project_id}/import-storyboard")
async def import_storyboard(
    project_id: UUID,
    files: List[UploadFile] = File(...),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Import storyboard frames"""
    # Verify project ownership
    result = await db.execute(
        select(Project).where(
            Project.id == project_id,
            Project.owner_id == current_user.id
        )
    )
    project = result.scalar_one_or_none()

    if not project:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Project not found"
        )

    uploaded_frames = []

    for i, file in enumerate(files):
        # Save file
        file_ext = os.path.splitext(file.filename)[1].lower()
        file_path = os.path.join(
            settings.UPLOAD_DIR,
            f"{project_id}_storyboard_{i}{file_ext}"
        )

        async with aiofiles.open(file_path, 'wb') as f:
            content = await file.read()
            await f.write(content)

        # Create asset
        asset = Asset(
            project_id=project_id,
            name=file.filename,
            asset_type=AssetType.STORYBOARD,
            file_path=file_path,
            file_size=len(content),
            mime_type=file.content_type,
            metadata={"frame_index": i}
        )
        db.add(asset)

        uploaded_frames.append({
            "filename": file.filename,
            "frame_index": i,
            "path": file_path
        })

    await db.commit()

    return {
        "project_id": str(project_id),
        "frames_uploaded": len(uploaded_frames),
        "frames": uploaded_frames
    }
