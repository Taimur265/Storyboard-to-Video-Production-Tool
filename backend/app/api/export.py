"""Export API endpoints"""
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pydantic import BaseModel
from typing import Optional, List
from uuid import UUID
import os

from ..core.database import get_db
from ..core.config import settings
from ..models.user import User
from ..models.project import Project, Scene, Shot
from ..engines.edit_assembler import EditAssemblySystem, ExportFormat
from ..engines.audio_controller import AudioDirectionController
from .auth import get_current_user

router = APIRouter()


class ExportRequest(BaseModel):
    project_id: str
    format: str = "mp4"  # mp4, mov, premiere_xml, final_cut_xml, davinci_edl
    include_audio: bool = True
    resolution: str = "1080p"


class SequenceExportRequest(BaseModel):
    scene_ids: List[str]
    format: str = "mp4"
    include_audio: bool = True


@router.post("/project")
async def export_project(
    request: ExportRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Export entire project"""
    # Get project
    result = await db.execute(
        select(Project).where(
            Project.id == request.project_id,
            Project.owner_id == current_user.id
        )
    )
    project = result.scalar_one_or_none()

    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    # Get all shots
    result = await db.execute(
        select(Shot)
        .join(Scene)
        .where(Scene.project_id == project.id)
        .order_by(Scene.order, Shot.order)
    )
    shots = result.scalars().all()

    if not shots:
        raise HTTPException(status_code=400, detail="No shots to export")

    # Convert to dict format
    shot_dicts = [
        {
            "id": str(s.id),
            "duration": s.duration,
            "generated_video_url": s.generated_video_url,
            "generated_audio_url": s.generated_audio_url,
            "transition_type": s.transition_type
        }
        for s in shots
        if s.generated_video_url
    ]

    if not shot_dicts:
        raise HTTPException(status_code=400, detail="No generated shots to export")

    # Assemble timeline
    assembler = EditAssemblySystem()
    result = assembler.assemble_sequence(shot_dicts, project.name)

    if not result.success:
        raise HTTPException(status_code=500, detail=f"Assembly failed: {result.errors}")

    # Export
    format_map = {
        "mp4": ExportFormat.MP4,
        "mov": ExportFormat.MOV,
        "premiere_xml": ExportFormat.PREMIERE_XML,
        "final_cut_xml": ExportFormat.FINAL_CUT_XML,
        "davinci_edl": ExportFormat.DAVINCI_EDL
    }

    export_format = format_map.get(request.format, ExportFormat.MP4)
    output_filename = f"{project.id}_{project.name}.{request.format}"
    output_path = os.path.join(settings.OUTPUT_DIR, output_filename)

    export_result = assembler.export_timeline(result.timeline, export_format, output_path)

    return {
        "project_id": str(project.id),
        "format": request.format,
        "output_path": output_path,
        "duration": result.timeline.duration,
        "shot_count": len(shot_dicts),
        "export_result": export_result
    }


@router.post("/sequence")
async def export_sequence(
    request: SequenceExportRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Export specific scenes as sequence"""
    all_shots = []

    for scene_id in request.scene_ids:
        result = await db.execute(
            select(Shot)
            .where(Shot.scene_id == scene_id)
            .order_by(Shot.order)
        )
        shots = result.scalars().all()
        all_shots.extend(shots)

    if not all_shots:
        raise HTTPException(status_code=400, detail="No shots to export")

    shot_dicts = [
        {
            "id": str(s.id),
            "duration": s.duration,
            "generated_video_url": s.generated_video_url,
            "generated_audio_url": s.generated_audio_url,
            "transition_type": s.transition_type
        }
        for s in all_shots
        if s.generated_video_url
    ]

    assembler = EditAssemblySystem()
    result = assembler.assemble_sequence(shot_dicts, "Sequence Export")

    format_map = {
        "mp4": ExportFormat.MP4,
        "mov": ExportFormat.MOV,
        "premiere_xml": ExportFormat.PREMIERE_XML,
        "final_cut_xml": ExportFormat.FINAL_CUT_XML,
        "davinci_edl": ExportFormat.DAVINCI_EDL
    }

    export_format = format_map.get(request.format, ExportFormat.MP4)
    output_path = os.path.join(settings.OUTPUT_DIR, f"sequence_export.{request.format}")

    export_result = assembler.export_timeline(result.timeline, export_format, output_path)

    return {
        "format": request.format,
        "output_path": output_path,
        "duration": result.timeline.duration,
        "shot_count": len(shot_dicts),
        "export_result": export_result
    }


@router.get("/timeline/{project_id}")
async def get_timeline_info(
    project_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get timeline information for a project"""
    result = await db.execute(
        select(Project).where(
            Project.id == project_id,
            Project.owner_id == current_user.id
        )
    )
    project = result.scalar_one_or_none()

    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    # Get shots
    result = await db.execute(
        select(Shot)
        .join(Scene)
        .where(Scene.project_id == project.id)
        .order_by(Scene.order, Shot.order)
    )
    shots = result.scalars().all()

    shot_dicts = [
        {
            "id": str(s.id),
            "duration": s.duration,
            "generated_video_url": s.generated_video_url,
            "generated_audio_url": s.generated_audio_url
        }
        for s in shots
    ]

    assembler = EditAssemblySystem()
    assembly = assembler.assemble_sequence(shot_dicts, project.name)

    return assembler.get_timeline_info(assembly.timeline)


@router.get("/audio-plan/{project_id}")
async def get_audio_plan(
    project_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get audio plan for a project"""
    result = await db.execute(
        select(Project).where(
            Project.id == project_id,
            Project.owner_id == current_user.id
        )
    )
    project = result.scalar_one_or_none()

    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    # Get shots
    result = await db.execute(
        select(Shot)
        .join(Scene)
        .where(Scene.project_id == project.id)
        .order_by(Scene.order, Shot.order)
    )
    shots = result.scalars().all()

    shot_dicts = [
        {
            "id": str(s.id),
            "duration": s.duration,
            "dialogue": s.dialogue,
            "action": s.action_description,
            "characters": [c.name for c in s.characters_in_shot] if s.characters_in_shot else [],
            "emotion": "neutral"
        }
        for s in shots
    ]

    controller = AudioDirectionController()
    audio_mix = controller.create_audio_plan(shot_dicts, project.genre or "neutral")

    return controller.export_audio_plan(audio_mix)


@router.get("/download/{filename}")
async def download_export(
    filename: str,
    current_user: User = Depends(get_current_user)
):
    """Download exported file"""
    file_path = os.path.join(settings.OUTPUT_DIR, filename)

    if not os.path.exists(file_path):
        raise HTTPException(status_code=404, detail="File not found")

    return FileResponse(
        path=file_path,
        filename=filename,
        media_type="application/octet-stream"
    )
