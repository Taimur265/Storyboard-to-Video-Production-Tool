"""Continuity Validator - Checks for continuity errors in generated content"""
from typing import List, Dict, Any, Optional
from dataclasses import dataclass, field
from enum import Enum


class ContinuityType(str, Enum):
    """Types of continuity to check"""
    SPATIAL = "spatial"
    TEMPORAL = "temporal"
    COSTUME = "costume"
    PROPS = "props"
    LIGHTING = "lighting"
    EYELINE = "eyeline"
    POSITION = "position"
    ACTION = "action"


class Severity(str, Enum):
    """Severity of continuity issues"""
    CRITICAL = "critical"
    MAJOR = "major"
    MINOR = "minor"
    SUGGESTION = "suggestion"


@dataclass
class ContinuityIssue:
    """A detected continuity issue"""
    id: str
    issue_type: ContinuityType
    severity: Severity
    description: str
    shot_a: str  # First shot ID
    shot_b: str  # Second shot ID
    timestamp_a: float
    timestamp_b: float
    suggestion: str
    auto_fixable: bool = False


@dataclass
class ShotState:
    """State of a shot for continuity tracking"""
    shot_id: str

    # Spatial
    camera_position: str  # left, center, right
    camera_angle: str
    screen_direction: str  # Which way subjects face/move

    # Characters
    character_positions: Dict[str, str]  # character -> position
    character_eyelines: Dict[str, str]  # character -> direction

    # Props
    props: List[str]
    prop_positions: Dict[str, str]

    # Environment
    lighting_direction: str
    time_of_day: str
    weather: str

    # Costume
    character_costumes: Dict[str, str]


@dataclass
class ContinuityReport:
    """Complete continuity report for a sequence"""
    sequence_id: str
    total_shots: int
    issues: List[ContinuityIssue]
    issue_count: int
    critical_count: int
    is_valid: bool
    suggestions: List[str]


class ContinuityValidator:
    """Validates continuity across shots and sequences"""

    def __init__(self):
        self.shot_states: Dict[str, ShotState] = {}

    def register_shot_state(self, state: ShotState) -> None:
        """Register the state of a shot"""
        self.shot_states[state.shot_id] = state

    def validate_sequence(
        self,
        shot_ids: List[str],
        check_types: Optional[List[ContinuityType]] = None
    ) -> ContinuityReport:
        """Validate continuity for a sequence of shots"""
        issues = []

        if check_types is None:
            check_types = list(ContinuityType)

        # Check each pair of consecutive shots
        for i in range(len(shot_ids) - 1):
            shot_a_id = shot_ids[i]
            shot_b_id = shot_ids[i + 1]

            state_a = self.shot_states.get(shot_a_id)
            state_b = self.shot_states.get(shot_b_id)

            if not state_a or not state_b:
                continue

            # Run each type of check
            if ContinuityType.SPATIAL in check_types:
                issues.extend(self._check_spatial_continuity(state_a, state_b, i))

            if ContinuityType.EYELINE in check_types:
                issues.extend(self._check_eyeline_continuity(state_a, state_b, i))

            if ContinuityType.POSITION in check_types:
                issues.extend(self._check_position_continuity(state_a, state_b, i))

            if ContinuityType.COSTUME in check_types:
                issues.extend(self._check_costume_continuity(state_a, state_b, i))

            if ContinuityType.PROPS in check_types:
                issues.extend(self._check_props_continuity(state_a, state_b, i))

            if ContinuityType.LIGHTING in check_types:
                issues.extend(self._check_lighting_continuity(state_a, state_b, i))

        # Count by severity
        critical_count = sum(1 for i in issues if i.severity == Severity.CRITICAL)

        # Generate suggestions
        suggestions = self._generate_suggestions(issues)

        return ContinuityReport(
            sequence_id="",
            total_shots=len(shot_ids),
            issues=issues,
            issue_count=len(issues),
            critical_count=critical_count,
            is_valid=critical_count == 0,
            suggestions=suggestions
        )

    def _check_spatial_continuity(
        self,
        state_a: ShotState,
        state_b: ShotState,
        index: int
    ) -> List[ContinuityIssue]:
        """Check spatial/180-degree rule continuity"""
        issues = []

        # Check 180-degree rule (screen direction)
        if state_a.screen_direction and state_b.screen_direction:
            if state_a.screen_direction != state_b.screen_direction:
                # Possible crossing the line
                issues.append(ContinuityIssue(
                    id=f"spatial_{index}",
                    issue_type=ContinuityType.SPATIAL,
                    severity=Severity.MAJOR,
                    description="Screen direction changed - possible 180-degree rule violation",
                    shot_a=state_a.shot_id,
                    shot_b=state_b.shot_id,
                    timestamp_a=0.0,
                    timestamp_b=0.0,
                    suggestion="Use a neutral shot or cutaway to re-establish spatial relationships",
                    auto_fixable=False
                ))

        return issues

    def _check_eyeline_continuity(
        self,
        state_a: ShotState,
        state_b: ShotState,
        index: int
    ) -> List[ContinuityIssue]:
        """Check eyeline match continuity"""
        issues = []

        # Characters should maintain consistent eyeline directions
        for character in state_a.character_eyelines:
            if character in state_b.character_eyelines:
                eyeline_a = state_a.character_eyelines[character]
                eyeline_b = state_b.character_eyelines[character]

                # Check for incompatible eyelines
                if self._are_eyelines_incompatible(eyeline_a, eyeline_b):
                    issues.append(ContinuityIssue(
                        id=f"eyeline_{index}_{character}",
                        issue_type=ContinuityType.EYELINE,
                        severity=Severity.MAJOR,
                        description=f"Eyeline mismatch for {character}",
                        shot_a=state_a.shot_id,
                        shot_b=state_b.shot_id,
                        timestamp_a=0.0,
                        timestamp_b=0.0,
                        suggestion=f"Adjust {character}'s eyeline to match previous shot",
                        auto_fixable=True
                    ))

        return issues

    def _are_eyelines_incompatible(self, eyeline_a: str, eyeline_b: str) -> bool:
        """Check if two eyelines are incompatible"""
        opposites = {
            "left": "right",
            "right": "left",
            "up": "down",
            "down": "up"
        }
        return opposites.get(eyeline_a) == eyeline_b

    def _check_position_continuity(
        self,
        state_a: ShotState,
        state_b: ShotState,
        index: int
    ) -> List[ContinuityIssue]:
        """Check character position continuity"""
        issues = []

        for character in state_a.character_positions:
            if character in state_b.character_positions:
                pos_a = state_a.character_positions[character]
                pos_b = state_b.character_positions[character]

                # Check for major position jumps without motivation
                if self._is_position_jump(pos_a, pos_b):
                    issues.append(ContinuityIssue(
                        id=f"position_{index}_{character}",
                        issue_type=ContinuityType.POSITION,
                        severity=Severity.MINOR,
                        description=f"Sudden position change for {character}",
                        shot_a=state_a.shot_id,
                        shot_b=state_b.shot_id,
                        timestamp_a=0.0,
                        timestamp_b=0.0,
                        suggestion="Add transition shot showing movement or use matching positions",
                        auto_fixable=False
                    ))

        return issues

    def _is_position_jump(self, pos_a: str, pos_b: str) -> bool:
        """Check if position change is a jump"""
        # Simplified: left to right or vice versa is a jump
        return (pos_a == "left" and pos_b == "right") or (pos_a == "right" and pos_b == "left")

    def _check_costume_continuity(
        self,
        state_a: ShotState,
        state_b: ShotState,
        index: int
    ) -> List[ContinuityIssue]:
        """Check costume continuity"""
        issues = []

        for character in state_a.character_costumes:
            if character in state_b.character_costumes:
                costume_a = state_a.character_costumes[character]
                costume_b = state_b.character_costumes[character]

                if costume_a != costume_b:
                    issues.append(ContinuityIssue(
                        id=f"costume_{index}_{character}",
                        issue_type=ContinuityType.COSTUME,
                        severity=Severity.CRITICAL,
                        description=f"Costume change for {character} without scene change",
                        shot_a=state_a.shot_id,
                        shot_b=state_b.shot_id,
                        timestamp_a=0.0,
                        timestamp_b=0.0,
                        suggestion="Match costumes between shots or add scene break",
                        auto_fixable=True
                    ))

        return issues

    def _check_props_continuity(
        self,
        state_a: ShotState,
        state_b: ShotState,
        index: int
    ) -> List[ContinuityIssue]:
        """Check props continuity"""
        issues = []

        # Props that appear in A but not in B
        missing_props = set(state_a.props) - set(state_b.props)
        for prop in missing_props:
            issues.append(ContinuityIssue(
                id=f"props_missing_{index}_{prop}",
                issue_type=ContinuityType.PROPS,
                severity=Severity.MINOR,
                description=f"Prop '{prop}' disappeared",
                shot_a=state_a.shot_id,
                shot_b=state_b.shot_id,
                timestamp_a=0.0,
                timestamp_b=0.0,
                suggestion=f"Add '{prop}' to second shot or show it being removed",
                auto_fixable=True
            ))

        # Props that appear in B but not in A
        new_props = set(state_b.props) - set(state_a.props)
        for prop in new_props:
            issues.append(ContinuityIssue(
                id=f"props_new_{index}_{prop}",
                issue_type=ContinuityType.PROPS,
                severity=Severity.MINOR,
                description=f"Prop '{prop}' appeared without introduction",
                shot_a=state_a.shot_id,
                shot_b=state_b.shot_id,
                timestamp_a=0.0,
                timestamp_b=0.0,
                suggestion=f"Show '{prop}' in previous shot or add insert showing it",
                auto_fixable=True
            ))

        return issues

    def _check_lighting_continuity(
        self,
        state_a: ShotState,
        state_b: ShotState,
        index: int
    ) -> List[ContinuityIssue]:
        """Check lighting continuity"""
        issues = []

        # Check lighting direction
        if state_a.lighting_direction != state_b.lighting_direction:
            issues.append(ContinuityIssue(
                id=f"lighting_{index}",
                issue_type=ContinuityType.LIGHTING,
                severity=Severity.MINOR,
                description="Lighting direction changed between shots",
                shot_a=state_a.shot_id,
                shot_b=state_b.shot_id,
                timestamp_a=0.0,
                timestamp_b=0.0,
                suggestion="Match key light direction between shots",
                auto_fixable=True
            ))

        # Check time of day
        if state_a.time_of_day != state_b.time_of_day:
            issues.append(ContinuityIssue(
                id=f"time_{index}",
                issue_type=ContinuityType.TEMPORAL,
                severity=Severity.MAJOR,
                description="Time of day changed within scene",
                shot_a=state_a.shot_id,
                shot_b=state_b.shot_id,
                timestamp_a=0.0,
                timestamp_b=0.0,
                suggestion="Match time of day or add time transition",
                auto_fixable=False
            ))

        return issues

    def _generate_suggestions(self, issues: List[ContinuityIssue]) -> List[str]:
        """Generate overall suggestions based on issues"""
        suggestions = []

        # Count issues by type
        type_counts = {}
        for issue in issues:
            type_counts[issue.issue_type] = type_counts.get(issue.issue_type, 0) + 1

        # Generate type-specific suggestions
        if type_counts.get(ContinuityType.SPATIAL, 0) > 2:
            suggestions.append("Consider adding establishing shots to clarify spatial relationships")

        if type_counts.get(ContinuityType.EYELINE, 0) > 3:
            suggestions.append("Review eyeline matches - consider using over-the-shoulder shots")

        if type_counts.get(ContinuityType.COSTUME, 0) > 0:
            suggestions.append("Create costume continuity breakdown for each scene")

        if type_counts.get(ContinuityType.PROPS, 0) > 3:
            suggestions.append("Create props list and track across shots")

        return suggestions

    def get_shot_requirements(
        self,
        previous_shot_id: str
    ) -> Dict[str, Any]:
        """Get requirements for next shot based on previous shot"""
        previous_state = self.shot_states.get(previous_shot_id)
        if not previous_state:
            return {}

        return {
            "screen_direction": previous_state.screen_direction,
            "character_positions": previous_state.character_positions,
            "character_eyelines": previous_state.character_eyelines,
            "character_costumes": previous_state.character_costumes,
            "props": previous_state.props,
            "lighting_direction": previous_state.lighting_direction,
            "time_of_day": previous_state.time_of_day
        }

    def auto_fix_issue(self, issue: ContinuityIssue) -> Dict[str, Any]:
        """Generate automatic fix for an issue"""
        if not issue.auto_fixable:
            return {"fixed": False, "reason": "Issue cannot be auto-fixed"}

        fix = {"fixed": True, "adjustments": {}}

        if issue.issue_type == ContinuityType.COSTUME:
            # Return the costume from shot A to apply to shot B
            state_a = self.shot_states.get(issue.shot_a)
            if state_a:
                fix["adjustments"]["costumes"] = state_a.character_costumes

        elif issue.issue_type == ContinuityType.EYELINE:
            # Return the eyeline from shot A
            state_a = self.shot_states.get(issue.shot_a)
            if state_a:
                fix["adjustments"]["eyelines"] = state_a.character_eyelines

        elif issue.issue_type == ContinuityType.PROPS:
            # Return the props from shot A
            state_a = self.shot_states.get(issue.shot_a)
            if state_a:
                fix["adjustments"]["props"] = state_a.props

        elif issue.issue_type == ContinuityType.LIGHTING:
            # Return lighting from shot A
            state_a = self.shot_states.get(issue.shot_a)
            if state_a:
                fix["adjustments"]["lighting_direction"] = state_a.lighting_direction

        return fix


# Convenience function
def create_continuity_validator() -> ContinuityValidator:
    """Create a new continuity validator"""
    return ContinuityValidator()
