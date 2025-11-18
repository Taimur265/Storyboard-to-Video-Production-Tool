"""Storyboard Interpretation System - Analyzes storyboard frames for shot planning"""
import base64
from typing import List, Dict, Any, Optional
from dataclasses import dataclass, field
from enum import Enum
import numpy as np
from PIL import Image
import io


class CompositionType(str, Enum):
    """Types of visual composition"""
    RULE_OF_THIRDS = "rule_of_thirds"
    CENTERED = "centered"
    DIAGONAL = "diagonal"
    GOLDEN_RATIO = "golden_ratio"
    SYMMETRICAL = "symmetrical"
    ASYMMETRICAL = "asymmetrical"
    FRAME_WITHIN_FRAME = "frame_within_frame"
    LEADING_LINES = "leading_lines"


class FrameType(str, Enum):
    """Types of shot framing"""
    EXTREME_WIDE = "extreme_wide"
    WIDE = "wide"
    FULL = "full"
    MEDIUM_WIDE = "medium_wide"
    MEDIUM = "medium"
    MEDIUM_CLOSE = "medium_close"
    CLOSE_UP = "close_up"
    EXTREME_CLOSE_UP = "extreme_close_up"


@dataclass
class BoundingBox:
    """Bounding box for detected elements"""
    x: int
    y: int
    width: int
    height: int
    confidence: float = 1.0


@dataclass
class DetectedCharacter:
    """A detected character in a storyboard frame"""
    bounding_box: BoundingBox
    position: str  # left, center, right
    size: str  # small, medium, large
    facing: str  # left, right, camera
    pose: str  # standing, sitting, etc.
    estimated_emotion: str


@dataclass
class DetectedElement:
    """A detected visual element in a frame"""
    element_type: str  # prop, furniture, vehicle, etc.
    bounding_box: BoundingBox
    label: str
    importance: str  # foreground, midground, background


@dataclass
class FrameAnalysis:
    """Complete analysis of a storyboard frame"""
    frame_index: int
    image_path: str

    # Composition
    composition_type: CompositionType
    frame_type: FrameType
    aspect_ratio: str

    # Camera
    camera_angle: str  # eye level, high, low, bird's eye, worm's eye
    camera_movement_hint: str  # static, pan left, tilt up, etc.

    # Content
    characters: List[DetectedCharacter]
    elements: List[DetectedElement]
    focal_point: tuple  # (x, y) normalized coordinates

    # Annotations (from user)
    annotations: List[str] = field(default_factory=list)
    notes: str = ""

    # Transition
    transition_to_next: str = "cut"  # cut, dissolve, wipe, etc.

    # Generation hints
    prompt_hints: List[str] = field(default_factory=list)
    style_hints: Dict[str, Any] = field(default_factory=dict)


@dataclass
class StoryboardSequence:
    """A sequence of analyzed storyboard frames"""
    frames: List[FrameAnalysis]
    overall_style: str
    color_palette: List[str]
    mood: str
    pacing: str  # slow, medium, fast


class StoryboardInterpreter:
    """Analyzes storyboard frames to extract shot planning information"""

    def __init__(self, ai_client=None):
        """Initialize with optional AI client for advanced analysis"""
        self.ai_client = ai_client

    async def analyze_frame(
        self,
        image_data: bytes,
        frame_index: int = 0,
        annotations: List[str] = None
    ) -> FrameAnalysis:
        """Analyze a single storyboard frame"""
        # Load image
        image = Image.open(io.BytesIO(image_data))
        img_array = np.array(image)

        # Get basic image properties
        height, width = img_array.shape[:2]
        aspect_ratio = self._calculate_aspect_ratio(width, height)

        # Analyze composition
        composition_type = self._analyze_composition(img_array)
        frame_type = self._estimate_frame_type(img_array)

        # Detect characters and elements
        characters = await self._detect_characters(img_array)
        elements = await self._detect_elements(img_array)

        # Determine focal point
        focal_point = self._find_focal_point(img_array, characters, elements)

        # Estimate camera angle
        camera_angle = self._estimate_camera_angle(img_array, characters)

        # Detect movement hints from frame content
        camera_movement_hint = self._detect_movement_hints(img_array)

        # Generate prompt hints
        prompt_hints = self._generate_prompt_hints(
            frame_type, composition_type, characters, elements
        )

        return FrameAnalysis(
            frame_index=frame_index,
            image_path="",
            composition_type=composition_type,
            frame_type=frame_type,
            aspect_ratio=aspect_ratio,
            camera_angle=camera_angle,
            camera_movement_hint=camera_movement_hint,
            characters=characters,
            elements=elements,
            focal_point=focal_point,
            annotations=annotations or [],
            prompt_hints=prompt_hints
        )

    async def analyze_sequence(
        self,
        frames: List[bytes],
        annotations: Dict[int, List[str]] = None
    ) -> StoryboardSequence:
        """Analyze a sequence of storyboard frames"""
        analyzed_frames = []

        for i, frame_data in enumerate(frames):
            frame_annotations = annotations.get(i, []) if annotations else []
            analysis = await self.analyze_frame(frame_data, i, frame_annotations)
            analyzed_frames.append(analysis)

        # Analyze sequence-level properties
        overall_style = self._determine_overall_style(analyzed_frames)
        color_palette = self._extract_color_palette(frames)
        mood = self._determine_mood(analyzed_frames)
        pacing = self._determine_pacing(analyzed_frames)

        # Infer transitions between frames
        self._infer_transitions(analyzed_frames)

        return StoryboardSequence(
            frames=analyzed_frames,
            overall_style=overall_style,
            color_palette=color_palette,
            mood=mood,
            pacing=pacing
        )

    def _calculate_aspect_ratio(self, width: int, height: int) -> str:
        """Calculate aspect ratio string"""
        ratio = width / height
        if abs(ratio - 16/9) < 0.1:
            return "16:9"
        elif abs(ratio - 4/3) < 0.1:
            return "4:3"
        elif abs(ratio - 2.35) < 0.1:
            return "2.35:1"
        elif abs(ratio - 1.85) < 0.1:
            return "1.85:1"
        elif abs(ratio - 1) < 0.1:
            return "1:1"
        else:
            return f"{width}:{height}"

    def _analyze_composition(self, img_array: np.ndarray) -> CompositionType:
        """Analyze the composition type of the frame"""
        height, width = img_array.shape[:2]

        # Convert to grayscale for analysis
        if len(img_array.shape) == 3:
            gray = np.mean(img_array, axis=2)
        else:
            gray = img_array

        # Find areas of high contrast/interest
        # Using simple gradient magnitude
        grad_x = np.abs(np.diff(gray, axis=1))
        grad_y = np.abs(np.diff(gray, axis=0))

        # Pad to original size
        grad_x = np.pad(grad_x, ((0, 0), (0, 1)), mode='edge')
        grad_y = np.pad(grad_y, ((0, 1), (0, 0)), mode='edge')
        gradient_mag = np.sqrt(grad_x**2 + grad_y**2)

        # Find center of mass of high-gradient areas
        threshold = np.percentile(gradient_mag, 90)
        interest_points = gradient_mag > threshold

        y_coords, x_coords = np.where(interest_points)
        if len(x_coords) == 0:
            return CompositionType.CENTERED

        center_x = np.mean(x_coords) / width
        center_y = np.mean(y_coords) / height

        # Determine composition based on center of interest
        # Rule of thirds points
        thirds_x = [1/3, 2/3]
        thirds_y = [1/3, 2/3]

        # Check if interest is near rule of thirds intersections
        for tx in thirds_x:
            for ty in thirds_y:
                if abs(center_x - tx) < 0.15 and abs(center_y - ty) < 0.15:
                    return CompositionType.RULE_OF_THIRDS

        # Check if centered
        if abs(center_x - 0.5) < 0.1 and abs(center_y - 0.5) < 0.1:
            return CompositionType.CENTERED

        # Check for symmetry
        left_half = gray[:, :width//2]
        right_half = np.fliplr(gray[:, width//2:])
        min_width = min(left_half.shape[1], right_half.shape[1])
        symmetry_score = np.mean(np.abs(left_half[:, :min_width] - right_half[:, :min_width]))
        if symmetry_score < 20:  # Low difference = high symmetry
            return CompositionType.SYMMETRICAL

        return CompositionType.ASYMMETRICAL

    def _estimate_frame_type(self, img_array: np.ndarray) -> FrameType:
        """Estimate the shot framing type"""
        # This would ideally use a trained model to detect face/body size
        # For now, we use heuristics based on detected regions

        height, width = img_array.shape[:2]

        # Simple heuristic: look for face-like regions
        # In a real implementation, use face detection

        # Use color variance as a proxy for subject size
        if len(img_array.shape) == 3:
            variance = np.var(img_array, axis=(0, 1)).mean()
        else:
            variance = np.var(img_array)

        # Higher variance often means more detail = closer shot
        if variance > 3000:
            return FrameType.CLOSE_UP
        elif variance > 2000:
            return FrameType.MEDIUM_CLOSE
        elif variance > 1000:
            return FrameType.MEDIUM
        elif variance > 500:
            return FrameType.MEDIUM_WIDE
        else:
            return FrameType.WIDE

    async def _detect_characters(self, img_array: np.ndarray) -> List[DetectedCharacter]:
        """Detect characters in the frame"""
        characters = []

        # In a real implementation, this would use:
        # - Face detection
        # - Pose estimation
        # - Person detection models

        # Placeholder: return empty list or use AI analysis
        if self.ai_client:
            # Use AI to describe characters in the image
            pass

        return characters

    async def _detect_elements(self, img_array: np.ndarray) -> List[DetectedElement]:
        """Detect visual elements in the frame"""
        elements = []

        # In a real implementation, this would use:
        # - Object detection models
        # - Semantic segmentation

        return elements

    def _find_focal_point(
        self,
        img_array: np.ndarray,
        characters: List[DetectedCharacter],
        elements: List[DetectedElement]
    ) -> tuple:
        """Determine the focal point of the frame"""
        height, width = img_array.shape[:2]

        # If characters detected, focal point is usually on them
        if characters:
            # Use first character's face/center
            char = characters[0]
            return (
                (char.bounding_box.x + char.bounding_box.width/2) / width,
                (char.bounding_box.y + char.bounding_box.height/3) / height  # Upper third for face
            )

        # Otherwise, use image saliency
        # Simple: highest contrast region
        if len(img_array.shape) == 3:
            gray = np.mean(img_array, axis=2)
        else:
            gray = img_array

        # Find brightest region (often focal point in storyboards)
        # Use local maxima of blurred image
        from scipy.ndimage import gaussian_filter
        blurred = gaussian_filter(gray, sigma=20)
        max_idx = np.unravel_index(np.argmax(blurred), blurred.shape)

        return (max_idx[1] / width, max_idx[0] / height)

    def _estimate_camera_angle(
        self,
        img_array: np.ndarray,
        characters: List[DetectedCharacter]
    ) -> str:
        """Estimate the camera angle"""
        height, width = img_array.shape[:2]

        # Analyze horizon line position
        if len(img_array.shape) == 3:
            gray = np.mean(img_array, axis=2)
        else:
            gray = img_array

        # Look for horizontal edges (potential horizon)
        edges_h = np.abs(np.diff(gray, axis=0))
        row_sums = np.sum(edges_h, axis=1)

        # Find strongest horizontal line
        horizon_row = np.argmax(row_sums)
        horizon_position = horizon_row / height

        # High horizon = high angle (looking down)
        # Low horizon = low angle (looking up)
        if horizon_position < 0.3:
            return "high_angle"
        elif horizon_position > 0.7:
            return "low_angle"
        else:
            return "eye_level"

    def _detect_movement_hints(self, img_array: np.ndarray) -> str:
        """Detect hints about intended camera movement"""
        # Look for directional elements like arrows, motion lines
        # In storyboards, these are often drawn in

        # For now, return static as default
        return "static"

    def _generate_prompt_hints(
        self,
        frame_type: FrameType,
        composition: CompositionType,
        characters: List[DetectedCharacter],
        elements: List[DetectedElement]
    ) -> List[str]:
        """Generate prompt hints for video generation"""
        hints = []

        # Frame type hints
        frame_hints = {
            FrameType.EXTREME_WIDE: "extreme wide shot, establishing shot",
            FrameType.WIDE: "wide shot, full environment visible",
            FrameType.FULL: "full shot, full body visible",
            FrameType.MEDIUM_WIDE: "medium wide shot, cowboy shot",
            FrameType.MEDIUM: "medium shot, waist up",
            FrameType.MEDIUM_CLOSE: "medium close-up, chest up",
            FrameType.CLOSE_UP: "close-up shot, face fills frame",
            FrameType.EXTREME_CLOSE_UP: "extreme close-up, detail shot",
        }
        hints.append(frame_hints.get(frame_type, ""))

        # Composition hints
        comp_hints = {
            CompositionType.RULE_OF_THIRDS: "rule of thirds composition",
            CompositionType.CENTERED: "centered composition, symmetrical",
            CompositionType.DIAGONAL: "diagonal composition, dynamic",
            CompositionType.SYMMETRICAL: "symmetrical framing",
        }
        if composition in comp_hints:
            hints.append(comp_hints[composition])

        return [h for h in hints if h]

    def _determine_overall_style(self, frames: List[FrameAnalysis]) -> str:
        """Determine overall visual style from frames"""
        # Analyze consistency in framing and composition
        frame_types = [f.frame_type for f in frames]

        # Check variety
        unique_types = len(set(frame_types))

        if unique_types < 3:
            return "consistent_framing"
        else:
            return "dynamic_framing"

    def _extract_color_palette(self, frames: List[bytes]) -> List[str]:
        """Extract dominant color palette from frames"""
        all_colors = []

        for frame_data in frames[:5]:  # Sample first 5 frames
            image = Image.open(io.BytesIO(frame_data))
            # Resize for speed
            image = image.resize((100, 100))
            img_array = np.array(image)

            if len(img_array.shape) == 3:
                # Get dominant colors using simple clustering
                pixels = img_array.reshape(-1, 3)
                # Simple: get mean color
                mean_color = np.mean(pixels, axis=0).astype(int)
                hex_color = '#{:02x}{:02x}{:02x}'.format(*mean_color)
                all_colors.append(hex_color)

        return all_colors

    def _determine_mood(self, frames: List[FrameAnalysis]) -> str:
        """Determine overall mood from frames"""
        # Analyze camera angles and compositions
        angles = [f.camera_angle for f in frames]

        high_angles = angles.count("high_angle")
        low_angles = angles.count("low_angle")

        if low_angles > high_angles:
            return "dramatic"
        elif high_angles > low_angles:
            return "observational"
        else:
            return "neutral"

    def _determine_pacing(self, frames: List[FrameAnalysis]) -> str:
        """Determine pacing from number and type of shots"""
        num_frames = len(frames)

        # More frames = faster pacing
        if num_frames > 20:
            return "fast"
        elif num_frames > 10:
            return "medium"
        else:
            return "slow"

    def _infer_transitions(self, frames: List[FrameAnalysis]) -> None:
        """Infer transitions between frames"""
        for i in range(len(frames) - 1):
            current = frames[i]
            next_frame = frames[i + 1]

            # Different scene = dissolve
            if current.frame_type != next_frame.frame_type:
                if abs(list(FrameType).index(current.frame_type) -
                       list(FrameType).index(next_frame.frame_type)) > 2:
                    current.transition_to_next = "dissolve"
                else:
                    current.transition_to_next = "cut"
            else:
                current.transition_to_next = "cut"

    def frame_to_shot_parameters(self, frame: FrameAnalysis) -> Dict[str, Any]:
        """Convert frame analysis to shot generation parameters"""
        return {
            "shot_type": frame.frame_type.value,
            "composition": frame.composition_type.value,
            "camera_angle": frame.camera_angle,
            "camera_movement": frame.camera_movement_hint,
            "prompt_additions": frame.prompt_hints,
            "focal_point": frame.focal_point,
            "transition": frame.transition_to_next,
        }


# Convenience functions
async def analyze_storyboard_frame(image_data: bytes) -> FrameAnalysis:
    """Analyze a single storyboard frame"""
    interpreter = StoryboardInterpreter()
    return await interpreter.analyze_frame(image_data)


async def analyze_storyboard_sequence(frames: List[bytes]) -> StoryboardSequence:
    """Analyze a sequence of storyboard frames"""
    interpreter = StoryboardInterpreter()
    return await interpreter.analyze_sequence(frames)
