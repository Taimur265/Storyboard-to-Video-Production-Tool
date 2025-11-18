"""Shot Planning Engine - Plans complete shot sequences from script/storyboard input"""
from typing import List, Dict, Any, Optional
from dataclasses import dataclass, field
from enum import Enum
import uuid

from .script_parser import ParsedScene, ParsedScript, DialogueBlock
from .cinematic_processor import CinematicLanguageProcessor


class ShotPurpose(str, Enum):
    """Purpose of a shot in the sequence"""
    ESTABLISHING = "establishing"
    MASTER = "master"
    COVERAGE_A = "coverage_a"
    COVERAGE_B = "coverage_b"
    INSERT = "insert"
    REACTION = "reaction"
    CUTAWAY = "cutaway"
    TRANSITION = "transition"


@dataclass
class PlannedShot:
    """A planned shot in the sequence"""
    id: str
    order: int
    purpose: ShotPurpose

    # Visual parameters
    shot_type: str
    camera_angle: str
    camera_movement: str
    composition: str
    focal_length: int

    # Content
    description: str
    action: str
    dialogue: Optional[str]
    characters: List[str]

    # Timing
    duration: float
    in_point: float
    out_point: float

    # Transitions
    transition_in: str
    transition_out: str

    # Generation
    prompt: str
    negative_prompt: str
    generation_params: Dict[str, Any] = field(default_factory=dict)

    # References
    storyboard_frame: Optional[str] = None
    reference_images: List[str] = field(default_factory=list)


@dataclass
class ShotSequence:
    """A complete shot sequence"""
    scene_id: str
    shots: List[PlannedShot]
    total_duration: float
    shot_count: int

    # Scene info
    location: str
    time_of_day: str
    mood: str

    # Coverage analysis
    coverage_complete: bool
    missing_coverage: List[str]


class ShotPlanningEngine:
    """Plans shot sequences from creative input"""

    def __init__(self):
        self.cinematic_processor = CinematicLanguageProcessor()

        # Standard shot patterns
        self.dialogue_patterns = {
            "two_person": [
                {"type": "master", "duration_ratio": 0.2},
                {"type": "ots_a", "duration_ratio": 0.25},
                {"type": "ots_b", "duration_ratio": 0.25},
                {"type": "close_a", "duration_ratio": 0.15},
                {"type": "close_b", "duration_ratio": 0.15},
            ],
            "single_speaker": [
                {"type": "medium", "duration_ratio": 0.4},
                {"type": "close", "duration_ratio": 0.4},
                {"type": "reaction", "duration_ratio": 0.2},
            ],
            "group": [
                {"type": "wide", "duration_ratio": 0.3},
                {"type": "medium_group", "duration_ratio": 0.3},
                {"type": "singles", "duration_ratio": 0.4},
            ],
        }

        # Action patterns
        self.action_patterns = {
            "chase": ["wide", "tracking", "close", "pov", "close"],
            "fight": ["wide", "medium", "close", "insert", "reaction"],
            "discovery": ["close_reaction", "pov", "insert", "reaction"],
            "entrance": ["establishing", "medium", "close"],
            "exit": ["medium", "wide", "establishing"],
        }

    def plan_from_script(self, script: ParsedScript) -> List[ShotSequence]:
        """Plan shot sequences for an entire script"""
        sequences = []

        for scene in script.scenes:
            sequence = self.plan_scene(scene)
            sequences.append(sequence)

        return sequences

    def plan_scene(self, scene: ParsedScene) -> ShotSequence:
        """Plan shots for a single scene"""
        shots = []
        current_time = 0.0

        # Start with establishing shot
        establishing = self._create_establishing_shot(scene, current_time)
        shots.append(establishing)
        current_time += establishing.duration

        # Analyze scene content
        has_dialogue = len(scene.dialogue_blocks) > 0
        has_action = len(scene.action_lines) > 0
        character_count = len(scene.characters)

        # Plan based on content
        if has_dialogue:
            dialogue_shots = self._plan_dialogue_coverage(
                scene.dialogue_blocks,
                scene.characters,
                current_time
            )
            shots.extend(dialogue_shots)
            current_time = shots[-1].out_point if shots else current_time

        if has_action:
            action_shots = self._plan_action_coverage(
                scene.action_lines,
                scene.characters,
                current_time
            )
            shots.extend(action_shots)
            current_time = shots[-1].out_point if shots else current_time

        # Add any camera directions from script
        for direction in scene.camera_directions:
            shot = self._shot_from_direction(direction, scene.characters, current_time)
            if shot:
                shots.append(shot)
                current_time = shot.out_point

        # Assign order
        for i, shot in enumerate(shots):
            shot.order = i

        # Analyze coverage
        coverage_complete, missing = self._analyze_coverage(shots, scene)

        return ShotSequence(
            scene_id=str(uuid.uuid4()),
            shots=shots,
            total_duration=current_time,
            shot_count=len(shots),
            location=scene.heading.location,
            time_of_day=scene.heading.time_of_day,
            mood=self._determine_mood(scene),
            coverage_complete=coverage_complete,
            missing_coverage=missing
        )

    def _create_establishing_shot(self, scene: ParsedScene, start_time: float) -> PlannedShot:
        """Create an establishing shot for a scene"""
        # Determine if interior or exterior
        is_exterior = scene.heading.int_ext in ["EXT", "EXT/INT"]

        duration = 4.0 if is_exterior else 3.0

        prompt = f"Establishing shot of {scene.heading.location}"
        if scene.heading.time_of_day:
            prompt += f", {scene.heading.time_of_day.lower()}"

        return PlannedShot(
            id=str(uuid.uuid4()),
            order=0,
            purpose=ShotPurpose.ESTABLISHING,
            shot_type="extreme_wide" if is_exterior else "wide",
            camera_angle="eye_level",
            camera_movement="static" if is_exterior else "slow_push",
            composition="centered",
            focal_length=24 if is_exterior else 35,
            description=f"Establishing shot of {scene.heading.location}",
            action="",
            dialogue=None,
            characters=[],
            duration=duration,
            in_point=start_time,
            out_point=start_time + duration,
            transition_in="cut",
            transition_out="cut",
            prompt=prompt,
            negative_prompt="text, watermark, blurry",
            generation_params={
                "style": "cinematic",
                "lighting": scene.heading.time_of_day.lower() if scene.heading.time_of_day else "day"
            }
        )

    def _plan_dialogue_coverage(
        self,
        dialogue_blocks: List[DialogueBlock],
        characters: List[str],
        start_time: float
    ) -> List[PlannedShot]:
        """Plan coverage for dialogue"""
        shots = []
        current_time = start_time

        # Determine dialogue pattern
        unique_speakers = list(set(db.character for db in dialogue_blocks))

        if len(unique_speakers) == 2:
            pattern = "two_person"
        elif len(unique_speakers) == 1:
            pattern = "single_speaker"
        else:
            pattern = "group"

        # Group dialogue by speaker for shot assignment
        dialogue_by_speaker: Dict[str, List[DialogueBlock]] = {}
        for db in dialogue_blocks:
            if db.character not in dialogue_by_speaker:
                dialogue_by_speaker[db.character] = []
            dialogue_by_speaker[db.character].append(db)

        # Create master shot first
        master_shot = self._create_master_shot(characters, dialogue_blocks, current_time)
        shots.append(master_shot)
        current_time = master_shot.out_point

        # Create coverage based on pattern
        if pattern == "two_person" and len(unique_speakers) >= 2:
            speaker_a, speaker_b = unique_speakers[:2]

            # Over the shoulder shots
            for i, db in enumerate(dialogue_blocks):
                speaker = db.character
                other = speaker_b if speaker == speaker_a else speaker_a

                # Duration based on dialogue length
                word_count = len(db.dialogue.split())
                duration = max(2.0, (word_count / 150) * 60)

                # Alternate between OTS and close-ups
                if i % 3 == 0:
                    shot_type = "over_the_shoulder"
                    camera_angle = "eye_level"
                else:
                    shot_type = "close_up"
                    camera_angle = "slight_low"

                shot = PlannedShot(
                    id=str(uuid.uuid4()),
                    order=len(shots),
                    purpose=ShotPurpose.COVERAGE_A if speaker == speaker_a else ShotPurpose.COVERAGE_B,
                    shot_type=shot_type,
                    camera_angle=camera_angle,
                    camera_movement="static",
                    composition="rule_of_thirds",
                    focal_length=85 if shot_type == "close_up" else 50,
                    description=f"{speaker} speaking",
                    action="",
                    dialogue=db.dialogue,
                    characters=[speaker, other] if shot_type == "over_the_shoulder" else [speaker],
                    duration=duration,
                    in_point=current_time,
                    out_point=current_time + duration,
                    transition_in="cut",
                    transition_out="cut",
                    prompt=f"{shot_type} of {speaker} speaking, {db.dialogue[:50]}...",
                    negative_prompt="text, watermark, blurry"
                )
                shots.append(shot)
                current_time = shot.out_point

                # Add reaction shot
                if i % 2 == 1:
                    reaction = self._create_reaction_shot(other, current_time)
                    shots.append(reaction)
                    current_time = reaction.out_point

        elif pattern == "single_speaker":
            speaker = unique_speakers[0]
            for i, db in enumerate(dialogue_blocks):
                word_count = len(db.dialogue.split())
                duration = max(2.0, (word_count / 150) * 60)

                shot = PlannedShot(
                    id=str(uuid.uuid4()),
                    order=len(shots),
                    purpose=ShotPurpose.COVERAGE_A,
                    shot_type="medium_close" if i % 2 == 0 else "close_up",
                    camera_angle="eye_level",
                    camera_movement="slow_push" if i == 0 else "static",
                    composition="centered",
                    focal_length=65,
                    description=f"{speaker} monologue",
                    action="",
                    dialogue=db.dialogue,
                    characters=[speaker],
                    duration=duration,
                    in_point=current_time,
                    out_point=current_time + duration,
                    transition_in="cut",
                    transition_out="cut",
                    prompt=f"Close-up of {speaker} speaking passionately",
                    negative_prompt="text, watermark, blurry"
                )
                shots.append(shot)
                current_time = shot.out_point

        return shots

    def _create_master_shot(
        self,
        characters: List[str],
        dialogue_blocks: List[DialogueBlock],
        start_time: float
    ) -> PlannedShot:
        """Create a master shot covering the scene"""
        # Master shot duration based on scene complexity
        duration = min(8.0, max(4.0, len(dialogue_blocks) * 1.5))

        char_list = ", ".join(characters[:3])
        if len(characters) > 3:
            char_list += f" and {len(characters) - 3} others"

        return PlannedShot(
            id=str(uuid.uuid4()),
            order=0,
            purpose=ShotPurpose.MASTER,
            shot_type="medium_wide",
            camera_angle="eye_level",
            camera_movement="slow_pan" if len(characters) > 2 else "static",
            composition="balanced",
            focal_length=35,
            description=f"Master shot with {char_list}",
            action="Scene master",
            dialogue=None,
            characters=characters,
            duration=duration,
            in_point=start_time,
            out_point=start_time + duration,
            transition_in="cut",
            transition_out="cut",
            prompt=f"Medium wide shot of {char_list} in conversation",
            negative_prompt="text, watermark, blurry"
        )

    def _create_reaction_shot(self, character: str, start_time: float) -> PlannedShot:
        """Create a reaction shot"""
        duration = 1.5

        return PlannedShot(
            id=str(uuid.uuid4()),
            order=0,
            purpose=ShotPurpose.REACTION,
            shot_type="close_up",
            camera_angle="eye_level",
            camera_movement="static",
            composition="rule_of_thirds",
            focal_length=85,
            description=f"{character} reaction",
            action="Reacting",
            dialogue=None,
            characters=[character],
            duration=duration,
            in_point=start_time,
            out_point=start_time + duration,
            transition_in="cut",
            transition_out="cut",
            prompt=f"Close-up reaction shot of {character}, listening intently",
            negative_prompt="text, watermark, blurry, talking"
        )

    def _plan_action_coverage(
        self,
        action_lines: List[str],
        characters: List[str],
        start_time: float
    ) -> List[PlannedShot]:
        """Plan coverage for action sequences"""
        shots = []
        current_time = start_time

        for action in action_lines:
            # Parse cinematic direction if present
            parsed = self.cinematic_processor.parse_direction(action)

            # Determine action type
            action_type = self._classify_action(action)

            # Get appropriate pattern
            pattern = self.action_patterns.get(action_type, ["medium"])

            # Create shot for this action
            duration = 3.0  # Base duration

            # Adjust based on action complexity
            word_count = len(action.split())
            duration = max(2.0, min(6.0, word_count * 0.3))

            shot_type = parsed.get("shot_size", {}).get("coverage", "medium")
            if not shot_type or shot_type == "medium":
                shot_type = "medium"

            shot = PlannedShot(
                id=str(uuid.uuid4()),
                order=len(shots),
                purpose=ShotPurpose.MASTER,
                shot_type=shot_type,
                camera_angle=parsed.get("camera_angle", {}).get("vertical_angle", "eye_level") or "eye_level",
                camera_movement=parsed.get("camera_movement", {}).get("type", "static") or "static",
                composition="dynamic",
                focal_length=35,
                description=action[:100],
                action=action,
                dialogue=None,
                characters=characters,
                duration=duration,
                in_point=current_time,
                out_point=current_time + duration,
                transition_in="cut",
                transition_out="cut",
                prompt=self._action_to_prompt(action),
                negative_prompt="text, watermark, blurry"
            )
            shots.append(shot)
            current_time = shot.out_point

        return shots

    def _classify_action(self, action: str) -> str:
        """Classify action type"""
        action_lower = action.lower()

        if any(word in action_lower for word in ["runs", "chases", "flees", "pursues"]):
            return "chase"
        elif any(word in action_lower for word in ["fights", "punches", "kicks", "attacks"]):
            return "fight"
        elif any(word in action_lower for word in ["discovers", "finds", "notices", "sees"]):
            return "discovery"
        elif any(word in action_lower for word in ["enters", "arrives", "walks in"]):
            return "entrance"
        elif any(word in action_lower for word in ["exits", "leaves", "walks out"]):
            return "exit"
        else:
            return "general"

    def _action_to_prompt(self, action: str) -> str:
        """Convert action description to generation prompt"""
        # Clean up screenplay conventions
        prompt = action.replace("(CONT'D)", "").replace("(O.S.)", "").strip()

        # Add cinematic quality
        prompt = f"Cinematic shot: {prompt}"

        return prompt

    def _shot_from_direction(
        self,
        direction: str,
        characters: List[str],
        start_time: float
    ) -> Optional[PlannedShot]:
        """Create a shot from explicit camera direction"""
        parsed = self.cinematic_processor.parse_direction(direction)

        if not any([parsed.get("shot_size"), parsed.get("camera_movement")]):
            return None

        duration = 3.0

        shot_info = parsed.get("shot_size", {})
        movement_info = parsed.get("camera_movement", {})

        return PlannedShot(
            id=str(uuid.uuid4()),
            order=0,
            purpose=ShotPurpose.MASTER,
            shot_type=shot_info.get("coverage", "medium"),
            camera_angle="eye_level",
            camera_movement=movement_info.get("type", "static"),
            composition="directed",
            focal_length=50,
            description=direction,
            action=direction,
            dialogue=None,
            characters=characters,
            duration=duration,
            in_point=start_time,
            out_point=start_time + duration,
            transition_in="cut",
            transition_out="cut",
            prompt=direction,
            negative_prompt="text, watermark, blurry"
        )

    def _determine_mood(self, scene: ParsedScene) -> str:
        """Determine the mood of a scene"""
        # Analyze dialogue and action for mood indicators
        all_text = " ".join(scene.action_lines)
        for db in scene.dialogue_blocks:
            all_text += " " + db.dialogue

        all_text_lower = all_text.lower()

        mood_keywords = {
            "tense": ["tense", "nervous", "afraid", "scared", "danger"],
            "romantic": ["love", "kiss", "embrace", "tender"],
            "comedic": ["laughs", "jokes", "funny", "humor"],
            "dramatic": ["reveals", "confronts", "accuses", "truth"],
            "action": ["runs", "fights", "chases", "explosion"],
            "melancholy": ["sad", "tears", "grief", "loss"],
        }

        for mood, keywords in mood_keywords.items():
            if any(kw in all_text_lower for kw in keywords):
                return mood

        return "neutral"

    def _analyze_coverage(
        self,
        shots: List[PlannedShot],
        scene: ParsedScene
    ) -> tuple:
        """Analyze if shot coverage is complete"""
        missing = []

        # Check for establishing shot
        has_establishing = any(s.purpose == ShotPurpose.ESTABLISHING for s in shots)
        if not has_establishing:
            missing.append("establishing shot")

        # Check for master
        has_master = any(s.purpose == ShotPurpose.MASTER for s in shots)
        if not has_master and len(scene.dialogue_blocks) > 0:
            missing.append("master shot")

        # Check character coverage
        for char in scene.characters:
            has_coverage = any(char in s.characters for s in shots)
            if not has_coverage:
                missing.append(f"coverage for {char}")

        return len(missing) == 0, missing

    def optimize_sequence(self, sequence: ShotSequence) -> ShotSequence:
        """Optimize a shot sequence for pacing and variety"""
        shots = sequence.shots.copy()

        # Remove consecutive duplicate shot types
        optimized = [shots[0]] if shots else []
        for shot in shots[1:]:
            if shot.shot_type != optimized[-1].shot_type:
                optimized.append(shot)
            else:
                # Vary the shot type
                if shot.shot_type == "close_up":
                    shot.shot_type = "medium_close"
                elif shot.shot_type == "medium":
                    shot.shot_type = "medium_wide"
                optimized.append(shot)

        # Recalculate timing
        current_time = 0.0
        for shot in optimized:
            shot.in_point = current_time
            shot.out_point = current_time + shot.duration
            current_time = shot.out_point

        sequence.shots = optimized
        sequence.total_duration = current_time
        sequence.shot_count = len(optimized)

        return sequence


# Convenience function
def plan_scene_shots(scene: ParsedScene) -> ShotSequence:
    """Plan shots for a scene"""
    planner = ShotPlanningEngine()
    return planner.plan_scene(scene)
