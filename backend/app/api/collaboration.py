"""Collaboration API endpoints"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pydantic import BaseModel
from typing import Optional, List
from uuid import UUID

from ..core.database import get_db
from ..models.user import User, Team, TeamMember, TeamRole
from ..models.project import Project
from .auth import get_current_user

router = APIRouter()


class TeamCreate(BaseModel):
    name: str
    description: Optional[str] = None


class TeamUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None


class TeamMemberAdd(BaseModel):
    email: str
    role: str = "editor"


class TeamResponse(BaseModel):
    id: str
    name: str
    description: Optional[str]
    member_count: int

    class Config:
        from_attributes = True


class TeamMemberResponse(BaseModel):
    id: str
    user_id: str
    email: str
    full_name: str
    role: str
    joined_at: str


class CommentCreate(BaseModel):
    content: str
    shot_id: Optional[str] = None
    timestamp: Optional[float] = None  # For time-based comments


@router.post("/teams", response_model=TeamResponse)
async def create_team(
    team_data: TeamCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Create a new team"""
    team = Team(
        name=team_data.name,
        description=team_data.description
    )
    db.add(team)
    await db.flush()

    # Add creator as owner
    member = TeamMember(
        user_id=current_user.id,
        team_id=team.id,
        role=TeamRole.OWNER
    )
    db.add(member)

    await db.commit()
    await db.refresh(team)

    return TeamResponse(
        id=str(team.id),
        name=team.name,
        description=team.description,
        member_count=1
    )


@router.get("/teams", response_model=List[TeamResponse])
async def list_teams(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """List user's teams"""
    result = await db.execute(
        select(Team)
        .join(TeamMember)
        .where(TeamMember.user_id == current_user.id)
    )
    teams = result.scalars().all()

    responses = []
    for team in teams:
        # Count members
        result = await db.execute(
            select(TeamMember).where(TeamMember.team_id == team.id)
        )
        member_count = len(result.scalars().all())

        responses.append(TeamResponse(
            id=str(team.id),
            name=team.name,
            description=team.description,
            member_count=member_count
        ))

    return responses


@router.get("/teams/{team_id}", response_model=TeamResponse)
async def get_team(
    team_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get a specific team"""
    # Verify membership
    result = await db.execute(
        select(TeamMember).where(
            TeamMember.team_id == team_id,
            TeamMember.user_id == current_user.id
        )
    )
    if not result.scalar_one_or_none():
        raise HTTPException(status_code=404, detail="Team not found")

    result = await db.execute(select(Team).where(Team.id == team_id))
    team = result.scalar_one_or_none()

    if not team:
        raise HTTPException(status_code=404, detail="Team not found")

    # Count members
    result = await db.execute(
        select(TeamMember).where(TeamMember.team_id == team_id)
    )
    member_count = len(result.scalars().all())

    return TeamResponse(
        id=str(team.id),
        name=team.name,
        description=team.description,
        member_count=member_count
    )


@router.get("/teams/{team_id}/members", response_model=List[TeamMemberResponse])
async def list_team_members(
    team_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """List team members"""
    result = await db.execute(
        select(TeamMember)
        .where(TeamMember.team_id == team_id)
    )
    members = result.scalars().all()

    responses = []
    for member in members:
        result = await db.execute(select(User).where(User.id == member.user_id))
        user = result.scalar_one_or_none()

        if user:
            responses.append(TeamMemberResponse(
                id=str(member.id),
                user_id=str(member.user_id),
                email=user.email,
                full_name=user.full_name,
                role=member.role.value,
                joined_at=member.joined_at.isoformat()
            ))

    return responses


@router.post("/teams/{team_id}/members")
async def add_team_member(
    team_id: UUID,
    member_data: TeamMemberAdd,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Add a member to team"""
    # Verify admin/owner role
    result = await db.execute(
        select(TeamMember).where(
            TeamMember.team_id == team_id,
            TeamMember.user_id == current_user.id,
            TeamMember.role.in_([TeamRole.OWNER, TeamRole.ADMIN])
        )
    )
    if not result.scalar_one_or_none():
        raise HTTPException(status_code=403, detail="Not authorized to add members")

    # Find user by email
    result = await db.execute(select(User).where(User.email == member_data.email))
    user = result.scalar_one_or_none()

    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    # Check if already member
    result = await db.execute(
        select(TeamMember).where(
            TeamMember.team_id == team_id,
            TeamMember.user_id == user.id
        )
    )
    if result.scalar_one_or_none():
        raise HTTPException(status_code=400, detail="User already a member")

    # Add member
    member = TeamMember(
        user_id=user.id,
        team_id=team_id,
        role=TeamRole(member_data.role)
    )
    db.add(member)
    await db.commit()

    return {"message": "Member added", "user_id": str(user.id)}


@router.delete("/teams/{team_id}/members/{user_id}")
async def remove_team_member(
    team_id: UUID,
    user_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Remove a member from team"""
    # Verify admin/owner role
    result = await db.execute(
        select(TeamMember).where(
            TeamMember.team_id == team_id,
            TeamMember.user_id == current_user.id,
            TeamMember.role.in_([TeamRole.OWNER, TeamRole.ADMIN])
        )
    )
    if not result.scalar_one_or_none():
        raise HTTPException(status_code=403, detail="Not authorized")

    # Find member
    result = await db.execute(
        select(TeamMember).where(
            TeamMember.team_id == team_id,
            TeamMember.user_id == user_id
        )
    )
    member = result.scalar_one_or_none()

    if not member:
        raise HTTPException(status_code=404, detail="Member not found")

    # Cannot remove owner
    if member.role == TeamRole.OWNER:
        raise HTTPException(status_code=400, detail="Cannot remove team owner")

    await db.delete(member)
    await db.commit()

    return {"message": "Member removed"}


@router.post("/projects/{project_id}/share")
async def share_project(
    project_id: UUID,
    team_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Share project with a team"""
    # Verify project ownership
    result = await db.execute(
        select(Project).where(
            Project.id == project_id,
            Project.owner_id == current_user.id
        )
    )
    project = result.scalar_one_or_none()

    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    # Verify team membership
    result = await db.execute(
        select(TeamMember).where(
            TeamMember.team_id == team_id,
            TeamMember.user_id == current_user.id
        )
    )
    if not result.scalar_one_or_none():
        raise HTTPException(status_code=403, detail="Not a team member")

    # Share project
    project.team_id = team_id
    await db.commit()

    return {"message": "Project shared with team", "team_id": str(team_id)}


@router.delete("/projects/{project_id}/share")
async def unshare_project(
    project_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Remove project from team"""
    result = await db.execute(
        select(Project).where(
            Project.id == project_id,
            Project.owner_id == current_user.id
        )
    )
    project = result.scalar_one_or_none()

    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    project.team_id = None
    await db.commit()

    return {"message": "Project unshared"}


@router.get("/projects/{project_id}/team-members")
async def get_project_collaborators(
    project_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get collaborators for a project"""
    result = await db.execute(select(Project).where(Project.id == project_id))
    project = result.scalar_one_or_none()

    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    collaborators = []

    # Add owner
    result = await db.execute(select(User).where(User.id == project.owner_id))
    owner = result.scalar_one_or_none()
    if owner:
        collaborators.append({
            "id": str(owner.id),
            "email": owner.email,
            "full_name": owner.full_name,
            "role": "owner"
        })

    # Add team members if shared
    if project.team_id:
        result = await db.execute(
            select(TeamMember).where(TeamMember.team_id == project.team_id)
        )
        members = result.scalars().all()

        for member in members:
            if member.user_id != project.owner_id:
                result = await db.execute(
                    select(User).where(User.id == member.user_id)
                )
                user = result.scalar_one_or_none()
                if user:
                    collaborators.append({
                        "id": str(user.id),
                        "email": user.email,
                        "full_name": user.full_name,
                        "role": member.role.value
                    })

    return collaborators
