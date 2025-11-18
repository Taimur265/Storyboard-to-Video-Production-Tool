"""Characters API endpoints"""
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pydantic import BaseModel
from typing import Optional, List
from uuid import UUID
import os
import aiofiles

from ..core.database import get_db
from ..core.config import settings
from ..models.user import User
from ..models.project import Project, Character
from .auth import get_current_user

router = APIRouter()


class CharacterCreate(BaseModel):
    project_id: str
    name: str
    description: Optional[str] = None
    age: Optional[str] = None
    gender: Optional[str] = None
    ethnicity: Optional[str] = None
    hair_color: Optional[str] = None
    hair_style: Optional[str] = None
    eye_color: Optional[str] = None
    height: Optional[str] = None
    build: Optional[str] = None
    default_costume: Optional[str] = None
    distinctive_features: Optional[str] = None


class CharacterUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    age: Optional[str] = None
    gender: Optional[str] = None
    ethnicity: Optional[str] = None
    hair_color: Optional[str] = None
    hair_style: Optional[str] = None
    eye_color: Optional[str] = None
    height: Optional[str] = None
    build: Optional[str] = None
    default_costume: Optional[str] = None
    distinctive_features: Optional[str] = None


class CharacterResponse(BaseModel):
    id: str
    project_id: str
    name: str
    description: Optional[str]
    age: Optional[str]
    gender: Optional[str]
    hair_color: Optional[str]
    eye_color: Optional[str]
    reference_images: List[str]

    class Config:
        from_attributes = True


@router.post("", response_model=CharacterResponse)
async def create_character(
    char_data: CharacterCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Create a new character"""
    # Verify project ownership
    result = await db.execute(
        select(Project).where(
            Project.id == char_data.project_id,
            Project.owner_id == current_user.id
        )
    )
    if not result.scalar_one_or_none():
        raise HTTPException(status_code=404, detail="Project not found")

    character = Character(
        project_id=UUID(char_data.project_id),
        name=char_data.name,
        description=char_data.description,
        age=char_data.age,
        gender=char_data.gender,
        ethnicity=char_data.ethnicity,
        hair_color=char_data.hair_color,
        hair_style=char_data.hair_style,
        eye_color=char_data.eye_color,
        height=char_data.height,
        build=char_data.build,
        default_costume=char_data.default_costume,
        distinctive_features=char_data.distinctive_features
    )
    db.add(character)
    await db.commit()
    await db.refresh(character)

    return CharacterResponse(
        id=str(character.id),
        project_id=str(character.project_id),
        name=character.name,
        description=character.description,
        age=character.age,
        gender=character.gender,
        hair_color=character.hair_color,
        eye_color=character.eye_color,
        reference_images=character.reference_images or []
    )


@router.get("/project/{project_id}", response_model=List[CharacterResponse])
async def list_characters(
    project_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """List characters for a project"""
    result = await db.execute(
        select(Character).where(Character.project_id == project_id)
    )
    characters = result.scalars().all()

    return [
        CharacterResponse(
            id=str(c.id),
            project_id=str(c.project_id),
            name=c.name,
            description=c.description,
            age=c.age,
            gender=c.gender,
            hair_color=c.hair_color,
            eye_color=c.eye_color,
            reference_images=c.reference_images or []
        )
        for c in characters
    ]


@router.get("/{character_id}", response_model=CharacterResponse)
async def get_character(
    character_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get a specific character"""
    result = await db.execute(select(Character).where(Character.id == character_id))
    character = result.scalar_one_or_none()

    if not character:
        raise HTTPException(status_code=404, detail="Character not found")

    return CharacterResponse(
        id=str(character.id),
        project_id=str(character.project_id),
        name=character.name,
        description=character.description,
        age=character.age,
        gender=character.gender,
        hair_color=character.hair_color,
        eye_color=character.eye_color,
        reference_images=character.reference_images or []
    )


@router.patch("/{character_id}", response_model=CharacterResponse)
async def update_character(
    character_id: UUID,
    char_data: CharacterUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Update a character"""
    result = await db.execute(select(Character).where(Character.id == character_id))
    character = result.scalar_one_or_none()

    if not character:
        raise HTTPException(status_code=404, detail="Character not found")

    for field, value in char_data.model_dump(exclude_unset=True).items():
        setattr(character, field, value)

    await db.commit()
    await db.refresh(character)

    return CharacterResponse(
        id=str(character.id),
        project_id=str(character.project_id),
        name=character.name,
        description=character.description,
        age=character.age,
        gender=character.gender,
        hair_color=character.hair_color,
        eye_color=character.eye_color,
        reference_images=character.reference_images or []
    )


@router.delete("/{character_id}")
async def delete_character(
    character_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Delete a character"""
    result = await db.execute(select(Character).where(Character.id == character_id))
    character = result.scalar_one_or_none()

    if not character:
        raise HTTPException(status_code=404, detail="Character not found")

    await db.delete(character)
    await db.commit()

    return {"message": "Character deleted"}


@router.post("/{character_id}/reference-image")
async def upload_reference_image(
    character_id: UUID,
    file: UploadFile = File(...),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Upload a reference image for a character"""
    result = await db.execute(select(Character).where(Character.id == character_id))
    character = result.scalar_one_or_none()

    if not character:
        raise HTTPException(status_code=404, detail="Character not found")

    # Save file
    file_ext = os.path.splitext(file.filename)[1].lower()
    file_path = os.path.join(
        settings.UPLOAD_DIR,
        f"char_{character_id}_ref_{len(character.reference_images or [])}{file_ext}"
    )

    async with aiofiles.open(file_path, 'wb') as f:
        content = await file.read()
        await f.write(content)

    # Update character
    if character.reference_images is None:
        character.reference_images = []
    character.reference_images.append(file_path)

    await db.commit()

    return {
        "character_id": str(character_id),
        "image_path": file_path,
        "total_references": len(character.reference_images)
    }


@router.get("/{character_id}/prompt")
async def get_character_prompt(
    character_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get character description as prompt"""
    from ..engines.character_manager import CharacterConsistencyManager

    result = await db.execute(select(Character).where(Character.id == character_id))
    character = result.scalar_one_or_none()

    if not character:
        raise HTTPException(status_code=404, detail="Character not found")

    manager = CharacterConsistencyManager()

    # Create profile from character
    profile = manager.create_character(
        name=character.name,
        description=character.description or "",
        appearance={
            "age_range": character.age,
            "gender": character.gender,
            "ethnicity": character.ethnicity,
            "hair_color": character.hair_color,
            "hair_style": character.hair_style,
            "eye_color": character.eye_color,
            "height": character.height,
            "build": character.build,
            "distinctive_features": [character.distinctive_features] if character.distinctive_features else []
        },
        costume={
            "description": character.default_costume
        }
    )

    return {
        "character_id": str(character_id),
        "name": character.name,
        "base_prompt": profile.base_prompt
    }
