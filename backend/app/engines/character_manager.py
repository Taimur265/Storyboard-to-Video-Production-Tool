"""Character Consistency Manager - Maintains character appearance across shots"""
from typing import List, Dict, Any, Optional
from dataclasses import dataclass, field
import uuid
import hashlib


@dataclass
class CharacterAppearance:
    """Visual attributes of a character"""
    # Physical
    age_range: str
    gender: str
    ethnicity: str
    height: str
    build: str

    # Face
    face_shape: str
    skin_tone: str
    eye_color: str
    eye_shape: str

    # Hair
    hair_color: str
    hair_style: str
    hair_length: str
    facial_hair: Optional[str] = None

    # Distinctive
    distinctive_features: List[str] = field(default_factory=list)
    scars_marks: List[str] = field(default_factory=list)


@dataclass
class CharacterCostume:
    """Costume/wardrobe for a character"""
    name: str  # e.g., "Business Attire", "Casual", "Scene 5 outfit"
    description: str

    # Components
    top: str
    bottom: str
    footwear: str
    outerwear: Optional[str] = None
    accessories: List[str] = field(default_factory=list)

    # Colors
    color_palette: List[str] = field(default_factory=list)
    patterns: List[str] = field(default_factory=list)


@dataclass
class CharacterProfile:
    """Complete character profile for consistency"""
    id: str
    name: str
    description: str

    # Visual identity
    appearance: CharacterAppearance
    default_costume: CharacterCostume
    alternate_costumes: List[CharacterCostume] = field(default_factory=list)

    # Reference images
    reference_images: List[str] = field(default_factory=list)
    generated_reference: Optional[str] = None

    # Embedding for AI consistency
    character_embedding: Optional[Dict[str, Any]] = None

    # Prompt components
    base_prompt: str = ""
    style_modifiers: List[str] = field(default_factory=list)


@dataclass
class ConsistencyCheck:
    """Result of a consistency check"""
    is_consistent: bool
    confidence: float
    issues: List[str]
    suggestions: List[str]


class CharacterConsistencyManager:
    """Manages character appearance consistency across shots"""

    def __init__(self, ai_client=None):
        """Initialize with optional AI client"""
        self.ai_client = ai_client
        self.character_profiles: Dict[str, CharacterProfile] = {}

    def create_character(
        self,
        name: str,
        description: str,
        appearance: Dict[str, Any],
        costume: Dict[str, Any]
    ) -> CharacterProfile:
        """Create a new character profile"""
        char_id = str(uuid.uuid4())

        # Build appearance
        char_appearance = CharacterAppearance(
            age_range=appearance.get("age_range", "adult"),
            gender=appearance.get("gender", ""),
            ethnicity=appearance.get("ethnicity", ""),
            height=appearance.get("height", "average"),
            build=appearance.get("build", "average"),
            face_shape=appearance.get("face_shape", "oval"),
            skin_tone=appearance.get("skin_tone", ""),
            eye_color=appearance.get("eye_color", ""),
            eye_shape=appearance.get("eye_shape", ""),
            hair_color=appearance.get("hair_color", ""),
            hair_style=appearance.get("hair_style", ""),
            hair_length=appearance.get("hair_length", ""),
            facial_hair=appearance.get("facial_hair"),
            distinctive_features=appearance.get("distinctive_features", []),
            scars_marks=appearance.get("scars_marks", [])
        )

        # Build costume
        char_costume = CharacterCostume(
            name=costume.get("name", "Default"),
            description=costume.get("description", ""),
            top=costume.get("top", ""),
            bottom=costume.get("bottom", ""),
            footwear=costume.get("footwear", ""),
            outerwear=costume.get("outerwear"),
            accessories=costume.get("accessories", []),
            color_palette=costume.get("color_palette", []),
            patterns=costume.get("patterns", [])
        )

        # Generate base prompt
        base_prompt = self._generate_base_prompt(name, char_appearance, char_costume)

        profile = CharacterProfile(
            id=char_id,
            name=name,
            description=description,
            appearance=char_appearance,
            default_costume=char_costume,
            base_prompt=base_prompt
        )

        self.character_profiles[char_id] = profile
        return profile

    def _generate_base_prompt(
        self,
        name: str,
        appearance: CharacterAppearance,
        costume: CharacterCostume
    ) -> str:
        """Generate the base prompt for character consistency"""
        parts = []

        # Core identity
        parts.append(f"{appearance.gender}")
        parts.append(f"{appearance.age_range}")
        if appearance.ethnicity:
            parts.append(f"{appearance.ethnicity}")

        # Physical
        if appearance.build != "average":
            parts.append(f"{appearance.build} build")

        # Hair
        if appearance.hair_color and appearance.hair_style:
            parts.append(f"{appearance.hair_color} {appearance.hair_style} hair")

        # Eyes
        if appearance.eye_color:
            parts.append(f"{appearance.eye_color} eyes")

        # Distinctive features
        for feature in appearance.distinctive_features[:3]:
            parts.append(feature)

        # Costume basics
        if costume.top:
            parts.append(f"wearing {costume.top}")
        if costume.bottom:
            parts.append(costume.bottom)

        return ", ".join(parts)

    def get_shot_prompt(
        self,
        character_id: str,
        shot_context: Dict[str, Any],
        costume_name: Optional[str] = None
    ) -> str:
        """Get character-specific prompt for a shot"""
        profile = self.character_profiles.get(character_id)
        if not profile:
            return ""

        prompt_parts = [profile.base_prompt]

        # Get specific costume if requested
        costume = profile.default_costume
        if costume_name:
            for alt in profile.alternate_costumes:
                if alt.name == costume_name:
                    costume = alt
                    break

        # Add costume details
        costume_prompt = self._costume_to_prompt(costume)
        if costume_prompt:
            prompt_parts.append(costume_prompt)

        # Add context-specific modifiers
        if shot_context.get("emotion"):
            prompt_parts.append(f"expressing {shot_context['emotion']}")

        if shot_context.get("action"):
            prompt_parts.append(shot_context["action"])

        if shot_context.get("lighting"):
            prompt_parts.append(f"{shot_context['lighting']} lighting")

        # Add style modifiers
        prompt_parts.extend(profile.style_modifiers)

        return ", ".join(prompt_parts)

    def _costume_to_prompt(self, costume: CharacterCostume) -> str:
        """Convert costume to prompt text"""
        parts = []

        if costume.top:
            parts.append(costume.top)
        if costume.bottom:
            parts.append(costume.bottom)
        if costume.outerwear:
            parts.append(costume.outerwear)

        if costume.color_palette:
            colors = " and ".join(costume.color_palette[:2])
            parts.append(f"in {colors}")

        return ", ".join(parts)

    def add_reference_image(self, character_id: str, image_path: str) -> None:
        """Add a reference image for a character"""
        profile = self.character_profiles.get(character_id)
        if profile:
            profile.reference_images.append(image_path)

    async def generate_character_reference(self, character_id: str) -> Optional[str]:
        """Generate a reference image for the character"""
        profile = self.character_profiles.get(character_id)
        if not profile:
            return None

        # Use AI to generate a consistent reference
        if self.ai_client:
            prompt = f"Character reference sheet, {profile.base_prompt}, multiple angles, neutral expression, clean background, character design"
            # Generate and save reference
            # Return path to generated image
            pass

        return None

    async def create_character_embedding(self, character_id: str) -> Dict[str, Any]:
        """Create an embedding for character consistency"""
        profile = self.character_profiles.get(character_id)
        if not profile:
            return {}

        # Create a deterministic embedding based on character attributes
        embedding = {
            "appearance_hash": self._hash_appearance(profile.appearance),
            "visual_features": self._extract_visual_features(profile),
            "prompt_embedding": profile.base_prompt,
        }

        profile.character_embedding = embedding
        return embedding

    def _hash_appearance(self, appearance: CharacterAppearance) -> str:
        """Create a hash of character appearance"""
        appearance_str = (
            f"{appearance.gender}{appearance.age_range}{appearance.ethnicity}"
            f"{appearance.hair_color}{appearance.hair_style}{appearance.eye_color}"
        )
        return hashlib.md5(appearance_str.encode()).hexdigest()

    def _extract_visual_features(self, profile: CharacterProfile) -> Dict[str, Any]:
        """Extract key visual features for consistency"""
        return {
            "hair": {
                "color": profile.appearance.hair_color,
                "style": profile.appearance.hair_style,
                "length": profile.appearance.hair_length
            },
            "face": {
                "shape": profile.appearance.face_shape,
                "skin_tone": profile.appearance.skin_tone
            },
            "eyes": {
                "color": profile.appearance.eye_color,
                "shape": profile.appearance.eye_shape
            },
            "build": profile.appearance.build,
            "distinctive": profile.appearance.distinctive_features
        }

    async def check_consistency(
        self,
        character_id: str,
        image_data: bytes
    ) -> ConsistencyCheck:
        """Check if an image is consistent with character profile"""
        profile = self.character_profiles.get(character_id)
        if not profile:
            return ConsistencyCheck(
                is_consistent=False,
                confidence=0.0,
                issues=["Character not found"],
                suggestions=[]
            )

        # In a real implementation, this would use vision AI to compare
        # For now, return a placeholder
        return ConsistencyCheck(
            is_consistent=True,
            confidence=0.85,
            issues=[],
            suggestions=[]
        )

    def get_consistency_prompt_additions(
        self,
        character_id: str,
        previous_shots: List[str]
    ) -> List[str]:
        """Get prompt additions to maintain consistency with previous shots"""
        profile = self.character_profiles.get(character_id)
        if not profile:
            return []

        additions = []

        # Add reference image guidance if available
        if profile.reference_images:
            additions.append("consistent with reference image")

        # Add embedding-based guidance
        if profile.character_embedding:
            additions.append("maintain character appearance consistency")

        # Add specific feature reminders
        if profile.appearance.distinctive_features:
            feature = profile.appearance.distinctive_features[0]
            additions.append(f"character has {feature}")

        return additions

    def add_costume(
        self,
        character_id: str,
        costume_data: Dict[str, Any]
    ) -> Optional[CharacterCostume]:
        """Add an alternate costume for a character"""
        profile = self.character_profiles.get(character_id)
        if not profile:
            return None

        costume = CharacterCostume(
            name=costume_data.get("name", f"Costume {len(profile.alternate_costumes) + 1}"),
            description=costume_data.get("description", ""),
            top=costume_data.get("top", ""),
            bottom=costume_data.get("bottom", ""),
            footwear=costume_data.get("footwear", ""),
            outerwear=costume_data.get("outerwear"),
            accessories=costume_data.get("accessories", []),
            color_palette=costume_data.get("color_palette", []),
            patterns=costume_data.get("patterns", [])
        )

        profile.alternate_costumes.append(costume)
        return costume

    def get_character(self, character_id: str) -> Optional[CharacterProfile]:
        """Get a character profile by ID"""
        return self.character_profiles.get(character_id)

    def get_character_by_name(self, name: str) -> Optional[CharacterProfile]:
        """Get a character profile by name"""
        for profile in self.character_profiles.values():
            if profile.name.lower() == name.lower():
                return profile
        return None

    def list_characters(self) -> List[CharacterProfile]:
        """List all character profiles"""
        return list(self.character_profiles.values())

    def export_character(self, character_id: str) -> Dict[str, Any]:
        """Export character profile as dictionary"""
        profile = self.character_profiles.get(character_id)
        if not profile:
            return {}

        return {
            "id": profile.id,
            "name": profile.name,
            "description": profile.description,
            "appearance": {
                "age_range": profile.appearance.age_range,
                "gender": profile.appearance.gender,
                "ethnicity": profile.appearance.ethnicity,
                "height": profile.appearance.height,
                "build": profile.appearance.build,
                "hair_color": profile.appearance.hair_color,
                "hair_style": profile.appearance.hair_style,
                "eye_color": profile.appearance.eye_color,
                "distinctive_features": profile.appearance.distinctive_features,
            },
            "costumes": [
                {
                    "name": profile.default_costume.name,
                    "description": profile.default_costume.description,
                    "top": profile.default_costume.top,
                    "bottom": profile.default_costume.bottom,
                }
            ] + [
                {
                    "name": c.name,
                    "description": c.description,
                    "top": c.top,
                    "bottom": c.bottom,
                }
                for c in profile.alternate_costumes
            ],
            "base_prompt": profile.base_prompt,
            "reference_images": profile.reference_images,
        }

    def import_character(self, data: Dict[str, Any]) -> CharacterProfile:
        """Import character from dictionary"""
        return self.create_character(
            name=data.get("name", "Imported Character"),
            description=data.get("description", ""),
            appearance=data.get("appearance", {}),
            costume=data.get("costumes", [{}])[0] if data.get("costumes") else {}
        )


# Convenience functions
def create_character_manager() -> CharacterConsistencyManager:
    """Create a new character consistency manager"""
    return CharacterConsistencyManager()
