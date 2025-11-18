"""Cinematic Language Processor - Translates film terminology to generation parameters"""
from typing import Dict, Any, List, Optional, Tuple
from dataclasses import dataclass
import re


@dataclass
class CameraSetup:
    """Complete camera setup parameters"""
    position: str
    angle: str
    height: str
    movement: str
    movement_speed: str
    lens: str
    focal_length: int
    aperture: str
    focus_distance: str


@dataclass
class LightingSetup:
    """Lighting configuration"""
    key_light: str
    fill_light: str
    back_light: str
    practicals: List[str]
    color_temperature: int
    mood: str


@dataclass
class GenerationParameters:
    """Parameters for video generation"""
    prompt: str
    negative_prompt: str
    camera_motion: Dict[str, Any]
    style_parameters: Dict[str, Any]
    duration: float
    fps: int


class CinematicLanguageProcessor:
    """Translates cinematic terminology into generation parameters"""

    # Shot size terminology
    SHOT_SIZES = {
        # Standard sizes
        "extreme wide shot": {"coverage": "full_environment", "subject_size": 0.05},
        "ews": {"coverage": "full_environment", "subject_size": 0.05},
        "establishing shot": {"coverage": "full_environment", "subject_size": 0.1},
        "wide shot": {"coverage": "full_body_with_environment", "subject_size": 0.2},
        "ws": {"coverage": "full_body_with_environment", "subject_size": 0.2},
        "long shot": {"coverage": "full_body_with_environment", "subject_size": 0.2},
        "ls": {"coverage": "full_body_with_environment", "subject_size": 0.2},
        "full shot": {"coverage": "full_body", "subject_size": 0.4},
        "fs": {"coverage": "full_body", "subject_size": 0.4},
        "medium wide shot": {"coverage": "knees_up", "subject_size": 0.5},
        "mws": {"coverage": "knees_up", "subject_size": 0.5},
        "cowboy shot": {"coverage": "mid_thigh_up", "subject_size": 0.55},
        "medium shot": {"coverage": "waist_up", "subject_size": 0.6},
        "ms": {"coverage": "waist_up", "subject_size": 0.6},
        "medium close-up": {"coverage": "chest_up", "subject_size": 0.7},
        "mcu": {"coverage": "chest_up", "subject_size": 0.7},
        "close-up": {"coverage": "face", "subject_size": 0.85},
        "cu": {"coverage": "face", "subject_size": 0.85},
        "big close-up": {"coverage": "face_tight", "subject_size": 0.9},
        "bcu": {"coverage": "face_tight", "subject_size": 0.9},
        "extreme close-up": {"coverage": "detail", "subject_size": 0.95},
        "ecu": {"coverage": "detail", "subject_size": 0.95},
        "insert": {"coverage": "object_detail", "subject_size": 0.9},
    }

    # Camera angles
    CAMERA_ANGLES = {
        "eye level": {"vertical_angle": 0, "feeling": "neutral"},
        "low angle": {"vertical_angle": -15, "feeling": "powerful"},
        "high angle": {"vertical_angle": 15, "feeling": "vulnerable"},
        "bird's eye": {"vertical_angle": 90, "feeling": "detached"},
        "worm's eye": {"vertical_angle": -90, "feeling": "imposing"},
        "dutch angle": {"roll": 15, "feeling": "unease"},
        "canted angle": {"roll": 15, "feeling": "unease"},
        "overhead": {"vertical_angle": 80, "feeling": "observational"},
    }

    # Camera movements
    CAMERA_MOVEMENTS = {
        "static": {"type": "none", "speed": 0},
        "pan left": {"type": "pan", "direction": "left", "axis": "y"},
        "pan right": {"type": "pan", "direction": "right", "axis": "y"},
        "tilt up": {"type": "tilt", "direction": "up", "axis": "x"},
        "tilt down": {"type": "tilt", "direction": "down", "axis": "x"},
        "dolly in": {"type": "dolly", "direction": "forward", "axis": "z"},
        "dolly out": {"type": "dolly", "direction": "backward", "axis": "z"},
        "push in": {"type": "dolly", "direction": "forward", "axis": "z"},
        "pull out": {"type": "dolly", "direction": "backward", "axis": "z"},
        "truck left": {"type": "truck", "direction": "left", "axis": "x"},
        "truck right": {"type": "truck", "direction": "right", "axis": "x"},
        "pedestal up": {"type": "pedestal", "direction": "up", "axis": "y"},
        "pedestal down": {"type": "pedestal", "direction": "down", "axis": "y"},
        "crane up": {"type": "crane", "direction": "up", "axis": "y"},
        "crane down": {"type": "crane", "direction": "down", "axis": "y"},
        "zoom in": {"type": "zoom", "direction": "in"},
        "zoom out": {"type": "zoom", "direction": "out"},
        "tracking shot": {"type": "tracking", "follows": "subject"},
        "follow shot": {"type": "tracking", "follows": "subject"},
        "arc shot": {"type": "arc", "around": "subject"},
        "orbit": {"type": "arc", "around": "subject"},
        "360": {"type": "arc", "around": "subject", "degrees": 360},
        "handheld": {"type": "handheld", "stability": "unstable"},
        "steadicam": {"type": "steadicam", "stability": "smooth"},
        "whip pan": {"type": "pan", "speed": "fast"},
        "crash zoom": {"type": "zoom", "direction": "in", "speed": "fast"},
    }

    # Shot compositions
    COMPOSITIONS = {
        "over the shoulder": {"type": "ots", "foreground": "shoulder", "depth": True},
        "ots": {"type": "ots", "foreground": "shoulder", "depth": True},
        "two shot": {"subjects": 2, "framing": "equal"},
        "three shot": {"subjects": 3, "framing": "equal"},
        "group shot": {"subjects": "multiple", "framing": "inclusive"},
        "single": {"subjects": 1},
        "clean single": {"subjects": 1, "isolated": True},
        "dirty single": {"subjects": 1, "foreground_element": True},
        "pov": {"type": "pov", "subjective": True},
        "point of view": {"type": "pov", "subjective": True},
        "reaction shot": {"type": "reaction", "focus": "response"},
    }

    # Lighting styles
    LIGHTING_STYLES = {
        "high key": {"contrast": "low", "mood": "bright", "shadows": "soft"},
        "low key": {"contrast": "high", "mood": "dark", "shadows": "hard"},
        "natural": {"source": "available", "mood": "realistic"},
        "motivated": {"source": "practical", "mood": "realistic"},
        "rembrandt": {"pattern": "rembrandt", "mood": "dramatic"},
        "split": {"pattern": "split", "mood": "dramatic"},
        "butterfly": {"pattern": "butterfly", "mood": "glamorous"},
        "loop": {"pattern": "loop", "mood": "natural"},
        "broad": {"pattern": "broad", "mood": "open"},
        "short": {"pattern": "short", "mood": "dramatic"},
        "silhouette": {"pattern": "silhouette", "mood": "mysterious"},
        "chiaroscuro": {"contrast": "extreme", "mood": "dramatic"},
        "film noir": {"contrast": "high", "shadows": "hard", "mood": "mysterious"},
        "golden hour": {"color_temp": 3000, "mood": "warm"},
        "magic hour": {"color_temp": 3000, "mood": "warm"},
        "blue hour": {"color_temp": 7000, "mood": "cool"},
        "moonlight": {"color_temp": 7500, "mood": "cool", "intensity": "low"},
    }

    # Transitions
    TRANSITIONS = {
        "cut": {"type": "cut", "duration": 0},
        "hard cut": {"type": "cut", "duration": 0, "style": "abrupt"},
        "smash cut": {"type": "cut", "duration": 0, "style": "jarring"},
        "match cut": {"type": "cut", "duration": 0, "style": "matched"},
        "jump cut": {"type": "cut", "duration": 0, "style": "discontinuous"},
        "dissolve": {"type": "dissolve", "duration": 1.0},
        "cross dissolve": {"type": "dissolve", "duration": 1.0},
        "fade in": {"type": "fade", "direction": "in", "duration": 1.0},
        "fade out": {"type": "fade", "direction": "out", "duration": 1.0},
        "fade to black": {"type": "fade", "color": "black", "duration": 1.0},
        "fade to white": {"type": "fade", "color": "white", "duration": 1.0},
        "wipe": {"type": "wipe", "duration": 0.5},
        "iris": {"type": "iris", "duration": 0.5},
        "l-cut": {"type": "split", "audio_leads": True},
        "j-cut": {"type": "split", "audio_leads": False},
    }

    # Speed/timing modifiers
    SPEED_MODIFIERS = {
        "slow motion": {"speed": 0.5, "fps_multiplier": 2},
        "slow-mo": {"speed": 0.5, "fps_multiplier": 2},
        "fast motion": {"speed": 2.0, "fps_multiplier": 0.5},
        "time lapse": {"speed": 10.0, "interval": "seconds"},
        "freeze frame": {"speed": 0, "duration": 2.0},
        "speed ramp": {"type": "variable", "curve": "ease"},
    }

    def __init__(self):
        """Initialize the processor"""
        self._build_patterns()

    def _build_patterns(self):
        """Build regex patterns for term detection"""
        # Combine all terms for pattern matching
        all_terms = []
        all_terms.extend(self.SHOT_SIZES.keys())
        all_terms.extend(self.CAMERA_ANGLES.keys())
        all_terms.extend(self.CAMERA_MOVEMENTS.keys())
        all_terms.extend(self.COMPOSITIONS.keys())
        all_terms.extend(self.LIGHTING_STYLES.keys())
        all_terms.extend(self.TRANSITIONS.keys())
        all_terms.extend(self.SPEED_MODIFIERS.keys())

        # Sort by length (longest first) for greedy matching
        all_terms.sort(key=len, reverse=True)

        # Build pattern
        escaped_terms = [re.escape(term) for term in all_terms]
        self.term_pattern = re.compile(
            r'\b(' + '|'.join(escaped_terms) + r')\b',
            re.IGNORECASE
        )

    def parse_direction(self, text: str) -> Dict[str, Any]:
        """Parse cinematic direction text into structured parameters"""
        text_lower = text.lower()
        result = {
            "shot_size": None,
            "camera_angle": None,
            "camera_movement": None,
            "composition": None,
            "lighting": None,
            "transition": None,
            "speed": None,
            "raw_terms": [],
        }

        # Find all cinematic terms
        matches = self.term_pattern.findall(text_lower)

        for match in matches:
            term = match.lower()
            result["raw_terms"].append(term)

            if term in self.SHOT_SIZES:
                result["shot_size"] = self.SHOT_SIZES[term]
            elif term in self.CAMERA_ANGLES:
                result["camera_angle"] = self.CAMERA_ANGLES[term]
            elif term in self.CAMERA_MOVEMENTS:
                result["camera_movement"] = self.CAMERA_MOVEMENTS[term]
            elif term in self.COMPOSITIONS:
                result["composition"] = self.COMPOSITIONS[term]
            elif term in self.LIGHTING_STYLES:
                result["lighting"] = self.LIGHTING_STYLES[term]
            elif term in self.TRANSITIONS:
                result["transition"] = self.TRANSITIONS[term]
            elif term in self.SPEED_MODIFIERS:
                result["speed"] = self.SPEED_MODIFIERS[term]

        return result

    def to_generation_parameters(
        self,
        parsed: Dict[str, Any],
        base_prompt: str,
        duration: float = 3.0
    ) -> GenerationParameters:
        """Convert parsed direction to generation parameters"""
        prompt_parts = [base_prompt]
        negative_parts = []
        camera_motion = {}
        style_params = {}

        # Shot size
        if parsed.get("shot_size"):
            shot = parsed["shot_size"]
            prompt_parts.append(f"{shot['coverage']} framing")
            style_params["subject_coverage"] = shot["subject_size"]

        # Camera angle
        if parsed.get("camera_angle"):
            angle = parsed["camera_angle"]
            if "vertical_angle" in angle:
                prompt_parts.append(f"camera angle {angle['vertical_angle']} degrees")
                camera_motion["vertical_angle"] = angle["vertical_angle"]
            if "roll" in angle:
                prompt_parts.append("dutch angle, tilted frame")
                camera_motion["roll"] = angle["roll"]

        # Camera movement
        if parsed.get("camera_movement"):
            movement = parsed["camera_movement"]
            camera_motion["type"] = movement.get("type", "none")
            camera_motion["direction"] = movement.get("direction", "")

            if movement["type"] == "pan":
                prompt_parts.append(f"camera panning {movement.get('direction', '')}")
            elif movement["type"] == "dolly":
                prompt_parts.append(f"camera dollying {movement.get('direction', '')}")
            elif movement["type"] == "tracking":
                prompt_parts.append("tracking shot following subject")
            elif movement["type"] == "handheld":
                prompt_parts.append("handheld camera, slight shake")
            elif movement["type"] == "steadicam":
                prompt_parts.append("smooth steadicam movement")
            elif movement["type"] == "arc":
                prompt_parts.append("camera arcing around subject")

        # Composition
        if parsed.get("composition"):
            comp = parsed["composition"]
            if comp.get("type") == "ots":
                prompt_parts.append("over the shoulder shot")
            elif comp.get("type") == "pov":
                prompt_parts.append("point of view shot, first person perspective")
            elif comp.get("subjects"):
                prompt_parts.append(f"{comp['subjects']} subjects in frame")

        # Lighting
        if parsed.get("lighting"):
            lighting = parsed["lighting"]
            if lighting.get("mood"):
                prompt_parts.append(f"{lighting['mood']} lighting")
            if lighting.get("contrast"):
                style_params["contrast"] = lighting["contrast"]
            if lighting.get("color_temp"):
                style_params["color_temperature"] = lighting["color_temp"]

        # Speed
        if parsed.get("speed"):
            speed = parsed["speed"]
            style_params["speed_multiplier"] = speed.get("speed", 1.0)

        # Build negative prompt
        negative_parts.extend([
            "blurry", "low quality", "distorted", "artifacts",
            "watermark", "text overlay"
        ])

        return GenerationParameters(
            prompt=", ".join(prompt_parts),
            negative_prompt=", ".join(negative_parts),
            camera_motion=camera_motion,
            style_parameters=style_params,
            duration=duration,
            fps=24
        )

    def interpret_screenplay_direction(self, text: str) -> Dict[str, Any]:
        """Interpret common screenplay action descriptions"""
        interpretations = {
            "camera_suggestions": [],
            "mood_indicators": [],
            "pacing_hints": [],
            "visual_elements": []
        }

        text_lower = text.lower()

        # Detect mood indicators
        mood_patterns = [
            (r'\b(tense|tension)\b', "tense", "tight framing, shallow depth"),
            (r'\b(peaceful|calm|serene)\b', "peaceful", "wide shots, slow movement"),
            (r'\b(chaotic|frantic)\b', "chaotic", "handheld, quick cuts"),
            (r'\b(romantic|intimate)\b', "romantic", "soft lighting, close-ups"),
            (r'\b(ominous|foreboding)\b', "ominous", "low angles, shadows"),
            (r'\b(triumphant|victorious)\b', "triumphant", "low angle, bright"),
        ]

        for pattern, mood, suggestion in mood_patterns:
            if re.search(pattern, text_lower):
                interpretations["mood_indicators"].append(mood)
                interpretations["camera_suggestions"].append(suggestion)

        # Detect pacing hints
        pacing_patterns = [
            (r'\bsuddenly\b', "sudden", "smash cut"),
            (r'\bslowly\b', "slow", "deliberate pacing"),
            (r'\bquickly\b', "fast", "quick cuts"),
            (r'\bmoment\b', "pause", "held shot"),
            (r'\bbeat\b', "pause", "held shot"),
        ]

        for pattern, pace, suggestion in pacing_patterns:
            if re.search(pattern, text_lower):
                interpretations["pacing_hints"].append((pace, suggestion))

        return interpretations

    def suggest_shot_sequence(
        self,
        scene_description: str,
        dialogue_count: int = 0
    ) -> List[Dict[str, Any]]:
        """Suggest a shot sequence for a scene"""
        suggestions = []

        # Start with establishing shot for new locations
        if any(word in scene_description.lower() for word in ["enters", "arrives", "new"]):
            suggestions.append({
                "shot_type": "establishing",
                "purpose": "orient audience",
                "suggested_duration": 3.0
            })

        # Coverage suggestions based on dialogue
        if dialogue_count > 0:
            # Two-person dialogue coverage
            suggestions.append({
                "shot_type": "master",
                "purpose": "scene coverage",
                "suggested_duration": 5.0
            })
            suggestions.append({
                "shot_type": "over_the_shoulder",
                "purpose": "dialogue coverage A",
                "suggested_duration": 3.0
            })
            suggestions.append({
                "shot_type": "over_the_shoulder_reverse",
                "purpose": "dialogue coverage B",
                "suggested_duration": 3.0
            })
            suggestions.append({
                "shot_type": "close_up",
                "purpose": "reaction shots",
                "suggested_duration": 2.0
            })

        # Action-based suggestions
        action_patterns = [
            (r'\b(runs|chases|flees)\b', "tracking", "follow action"),
            (r'\b(looks at|notices|sees)\b', "pov_insert", "show what character sees"),
            (r'\b(picks up|grabs|holds)\b', "insert", "detail shot of object"),
            (r'\b(embraces|hugs|kisses)\b', "two_shot_close", "intimate framing"),
        ]

        for pattern, shot_type, purpose in action_patterns:
            if re.search(pattern, scene_description.lower()):
                suggestions.append({
                    "shot_type": shot_type,
                    "purpose": purpose,
                    "suggested_duration": 2.5
                })

        return suggestions

    def get_lens_suggestion(self, shot_type: str, mood: str = "neutral") -> Dict[str, Any]:
        """Suggest lens settings for a shot type"""
        lens_guides = {
            "extreme_wide": {"focal_length": 14, "aperture": "f/8", "notes": "deep focus"},
            "wide": {"focal_length": 24, "aperture": "f/5.6", "notes": "environmental context"},
            "medium": {"focal_length": 35, "aperture": "f/4", "notes": "natural perspective"},
            "close_up": {"focal_length": 85, "aperture": "f/2", "notes": "shallow depth, flattering"},
            "extreme_close_up": {"focal_length": 100, "aperture": "f/2.8", "notes": "macro detail"},
        }

        base = lens_guides.get(shot_type, lens_guides["medium"])

        # Adjust for mood
        if mood == "dramatic":
            base["aperture"] = "f/1.4"  # Shallower depth
        elif mood == "documentary":
            base["focal_length"] = min(base["focal_length"], 35)  # Wider lens
            base["aperture"] = "f/4"

        return base


# Convenience function
def process_cinematic_direction(text: str) -> Dict[str, Any]:
    """Process cinematic direction text"""
    processor = CinematicLanguageProcessor()
    return processor.parse_direction(text)
