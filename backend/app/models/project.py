"""Project, scene, shot, and asset models"""
import uuid
from datetime import datetime
from typing import Optional
from sqlalchemy import String, Text, Integer, Float, Boolean, DateTime, ForeignKey, JSON, Enum as SQLEnum
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.dialects.postgresql import UUID
import enum
from ..core.database import Base


class ProjectStatus(str, enum.Enum):
    """Project status"""
    DRAFT = "draft"
    IN_PROGRESS = "in_progress"
    REVIEW = "review"
    COMPLETED = "completed"
    ARCHIVED = "archived"


class Project(Base):
    """Project model"""
    __tablename__ = "projects"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=True)
    owner_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    team_id: Mapped[Optional[uuid.UUID]] = mapped_column(UUID(as_uuid=True), ForeignKey("teams.id"), nullable=True)
    status: Mapped[ProjectStatus] = mapped_column(SQLEnum(ProjectStatus), default=ProjectStatus.DRAFT)

    # Visual treatment settings
    genre: Mapped[str] = mapped_column(String(100), nullable=True)
    color_palette: Mapped[dict] = mapped_column(JSON, default=dict)
    lighting_style: Mapped[str] = mapped_column(String(100), nullable=True)
    era_setting: Mapped[str] = mapped_column(String(100), nullable=True)
    aspect_ratio: Mapped[str] = mapped_column(String(20), default="16:9")

    # Metadata
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    owner: Mapped["User"] = relationship("User", back_populates="projects")
    team: Mapped["Team"] = relationship("Team", back_populates="projects")
    scenes: Mapped[list["Scene"]] = relationship("Scene", back_populates="project", cascade="all, delete-orphan", order_by="Scene.order")
    characters: Mapped[list["Character"]] = relationship("Character", back_populates="project", cascade="all, delete-orphan")
    assets: Mapped[list["Asset"]] = relationship("Asset", back_populates="project", cascade="all, delete-orphan")


class Scene(Base):
    """Scene model"""
    __tablename__ = "scenes"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    project_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("projects.id"), nullable=False)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=True)
    order: Mapped[int] = mapped_column(Integer, default=0)

    # Scene settings
    location: Mapped[str] = mapped_column(String(255), nullable=True)
    time_of_day: Mapped[str] = mapped_column(String(50), nullable=True)
    weather: Mapped[str] = mapped_column(String(50), nullable=True)
    mood: Mapped[str] = mapped_column(String(100), nullable=True)

    # Script content
    script_content: Mapped[str] = mapped_column(Text, nullable=True)
    parsed_elements: Mapped[dict] = mapped_column(JSON, default=dict)

    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    project: Mapped["Project"] = relationship("Project", back_populates="scenes")
    shots: Mapped[list["Shot"]] = relationship("Shot", back_populates="scene", cascade="all, delete-orphan", order_by="Shot.order")


class ShotType(str, enum.Enum):
    """Shot types"""
    WIDE = "wide"
    MEDIUM = "medium"
    CLOSE_UP = "close_up"
    EXTREME_CLOSE_UP = "extreme_close_up"
    OVER_THE_SHOULDER = "over_the_shoulder"
    POV = "pov"
    AERIAL = "aerial"
    LOW_ANGLE = "low_angle"
    HIGH_ANGLE = "high_angle"
    DUTCH_ANGLE = "dutch_angle"
    TWO_SHOT = "two_shot"
    GROUP = "group"


class CameraMovement(str, enum.Enum):
    """Camera movements"""
    STATIC = "static"
    PAN = "pan"
    TILT = "tilt"
    DOLLY = "dolly"
    TRUCK = "truck"
    PEDESTAL = "pedestal"
    ZOOM = "zoom"
    CRANE = "crane"
    HANDHELD = "handheld"
    STEADICAM = "steadicam"
    TRACKING = "tracking"
    PUSH_IN = "push_in"
    PULL_OUT = "pull_out"


class Shot(Base):
    """Shot model"""
    __tablename__ = "shots"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    scene_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("scenes.id"), nullable=False)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=True)
    order: Mapped[int] = mapped_column(Integer, default=0)

    # Shot specifications
    shot_type: Mapped[ShotType] = mapped_column(SQLEnum(ShotType), default=ShotType.MEDIUM)
    camera_movement: Mapped[CameraMovement] = mapped_column(SQLEnum(CameraMovement), default=CameraMovement.STATIC)
    duration: Mapped[float] = mapped_column(Float, default=3.0)  # seconds

    # Camera details
    camera_angle: Mapped[str] = mapped_column(String(100), nullable=True)
    lens: Mapped[str] = mapped_column(String(50), nullable=True)
    focus_point: Mapped[str] = mapped_column(String(255), nullable=True)

    # Content details
    action_description: Mapped[str] = mapped_column(Text, nullable=True)
    dialogue: Mapped[str] = mapped_column(Text, nullable=True)
    sound_effects: Mapped[list] = mapped_column(JSON, default=list)

    # Generation parameters
    prompt: Mapped[str] = mapped_column(Text, nullable=True)
    negative_prompt: Mapped[str] = mapped_column(Text, nullable=True)
    generation_params: Mapped[dict] = mapped_column(JSON, default=dict)

    # Storyboard reference
    storyboard_frame_url: Mapped[str] = mapped_column(String(500), nullable=True)

    # Generated content
    generated_video_url: Mapped[str] = mapped_column(String(500), nullable=True)
    generated_audio_url: Mapped[str] = mapped_column(String(500), nullable=True)
    thumbnail_url: Mapped[str] = mapped_column(String(500), nullable=True)

    # Status
    is_generated: Mapped[bool] = mapped_column(Boolean, default=False)
    is_approved: Mapped[bool] = mapped_column(Boolean, default=False)

    # Transition
    transition_type: Mapped[str] = mapped_column(String(50), default="cut")
    transition_duration: Mapped[float] = mapped_column(Float, default=0.0)

    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    scene: Mapped["Scene"] = relationship("Scene", back_populates="shots")
    characters_in_shot: Mapped[list["Character"]] = relationship("Character", secondary="shot_characters", back_populates="shots")


class Character(Base):
    """Character model for consistency tracking"""
    __tablename__ = "characters"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    project_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("projects.id"), nullable=False)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=True)

    # Visual attributes
    age: Mapped[str] = mapped_column(String(50), nullable=True)
    gender: Mapped[str] = mapped_column(String(50), nullable=True)
    ethnicity: Mapped[str] = mapped_column(String(100), nullable=True)
    hair_color: Mapped[str] = mapped_column(String(50), nullable=True)
    hair_style: Mapped[str] = mapped_column(String(100), nullable=True)
    eye_color: Mapped[str] = mapped_column(String(50), nullable=True)
    height: Mapped[str] = mapped_column(String(50), nullable=True)
    build: Mapped[str] = mapped_column(String(50), nullable=True)

    # Costume and props
    default_costume: Mapped[str] = mapped_column(Text, nullable=True)
    distinctive_features: Mapped[str] = mapped_column(Text, nullable=True)

    # Reference images
    reference_images: Mapped[list] = mapped_column(JSON, default=list)

    # Generation embedding
    character_embedding: Mapped[dict] = mapped_column(JSON, default=dict)

    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    project: Mapped["Project"] = relationship("Project", back_populates="characters")
    shots: Mapped[list["Shot"]] = relationship("Shot", secondary="shot_characters", back_populates="characters_in_shot")


# Association table for shots and characters
from sqlalchemy import Table, Column
shot_characters = Table(
    "shot_characters",
    Base.metadata,
    Column("shot_id", UUID(as_uuid=True), ForeignKey("shots.id"), primary_key=True),
    Column("character_id", UUID(as_uuid=True), ForeignKey("characters.id"), primary_key=True),
)


class AssetType(str, enum.Enum):
    """Asset types"""
    SCRIPT = "script"
    STORYBOARD = "storyboard"
    REFERENCE_IMAGE = "reference_image"
    REFERENCE_VIDEO = "reference_video"
    AUDIO = "audio"
    MUSIC = "music"
    GENERATED_VIDEO = "generated_video"
    EXPORT = "export"


class Asset(Base):
    """Asset model for file management"""
    __tablename__ = "assets"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    project_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("projects.id"), nullable=False)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    asset_type: Mapped[AssetType] = mapped_column(SQLEnum(AssetType), nullable=False)
    file_path: Mapped[str] = mapped_column(String(500), nullable=False)
    file_size: Mapped[int] = mapped_column(Integer, nullable=True)
    mime_type: Mapped[str] = mapped_column(String(100), nullable=True)
    metadata: Mapped[dict] = mapped_column(JSON, default=dict)

    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    # Relationships
    project: Mapped["Project"] = relationship("Project", back_populates="assets")


# Import for type hints
from .user import User, Team
