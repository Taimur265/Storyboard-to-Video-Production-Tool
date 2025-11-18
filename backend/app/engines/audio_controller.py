"""Audio Direction Controller - Generates placeholder audio for pre-visualization"""
from typing import List, Dict, Any, Optional
from dataclasses import dataclass, field
from enum import Enum
import uuid


class AudioType(str, Enum):
    """Types of audio elements"""
    DIALOGUE = "dialogue"
    MUSIC = "music"
    AMBIENT = "ambient"
    SOUND_EFFECT = "sound_effect"
    FOLEY = "foley"
    VOICE_OVER = "voice_over"


class MusicMood(str, Enum):
    """Music mood categories"""
    TENSE = "tense"
    ROMANTIC = "romantic"
    ACTION = "action"
    SAD = "sad"
    HAPPY = "happy"
    MYSTERIOUS = "mysterious"
    EPIC = "epic"
    PEACEFUL = "peaceful"
    COMEDIC = "comedic"
    DRAMATIC = "dramatic"


@dataclass
class AudioCue:
    """A single audio cue"""
    id: str
    audio_type: AudioType
    description: str

    # Timing
    start_time: float
    duration: float
    fade_in: float = 0.0
    fade_out: float = 0.0

    # Properties
    volume: float = 1.0  # 0.0 to 1.0
    pan: float = 0.0  # -1.0 (left) to 1.0 (right)

    # Generation
    prompt: str = ""
    generated_file: Optional[str] = None


@dataclass
class DialogueCue(AudioCue):
    """Dialogue-specific cue"""
    character: str = ""
    text: str = ""
    emotion: str = "neutral"
    voice_style: str = "natural"


@dataclass
class MusicCue(AudioCue):
    """Music-specific cue"""
    mood: MusicMood = MusicMood.DRAMATIC
    tempo: str = "medium"  # slow, medium, fast
    genre: str = "orchestral"
    instruments: List[str] = field(default_factory=list)


@dataclass
class SoundEffectCue(AudioCue):
    """Sound effect-specific cue"""
    effect_name: str = ""
    intensity: str = "medium"  # soft, medium, hard
    spatial: bool = False  # 3D positioned


@dataclass
class AmbientCue(AudioCue):
    """Ambient/atmosphere cue"""
    environment: str = ""
    elements: List[str] = field(default_factory=list)
    density: str = "medium"  # sparse, medium, dense


@dataclass
class AudioTrack:
    """A complete audio track with multiple cues"""
    id: str
    name: str
    track_type: AudioType
    cues: List[AudioCue]
    volume: float = 1.0
    muted: bool = False


@dataclass
class AudioMix:
    """Complete audio mix for a sequence"""
    sequence_id: str
    tracks: List[AudioTrack]
    master_volume: float = 1.0
    duration: float = 0.0


class AudioDirectionController:
    """Controls audio generation and mixing for pre-visualization"""

    def __init__(self, ai_client=None):
        """Initialize with optional AI client"""
        self.ai_client = ai_client

        # Sound effect library (simplified)
        self.sfx_library = {
            "footsteps": ["footsteps_wood", "footsteps_concrete", "footsteps_grass"],
            "doors": ["door_open", "door_close", "door_slam"],
            "impacts": ["punch", "slap", "crash"],
            "vehicles": ["car_start", "car_drive", "car_stop"],
            "nature": ["wind", "rain", "thunder", "birds"],
            "urban": ["traffic", "crowd", "sirens"],
        }

        # Music templates
        self.music_templates = {
            MusicMood.TENSE: {
                "tempo": "medium",
                "key": "minor",
                "instruments": ["strings", "percussion"],
                "dynamics": "building"
            },
            MusicMood.ROMANTIC: {
                "tempo": "slow",
                "key": "major",
                "instruments": ["piano", "strings"],
                "dynamics": "gentle"
            },
            MusicMood.ACTION: {
                "tempo": "fast",
                "key": "minor",
                "instruments": ["orchestra", "percussion", "brass"],
                "dynamics": "intense"
            },
            MusicMood.SAD: {
                "tempo": "slow",
                "key": "minor",
                "instruments": ["piano", "cello"],
                "dynamics": "soft"
            },
            MusicMood.EPIC: {
                "tempo": "medium",
                "key": "major",
                "instruments": ["full_orchestra", "choir"],
                "dynamics": "powerful"
            },
        }

    def create_audio_plan(
        self,
        shots: List[Dict[str, Any]],
        scene_mood: str = "neutral"
    ) -> AudioMix:
        """Create an audio plan for a sequence of shots"""
        tracks = []

        # Create dialogue track
        dialogue_track = self._create_dialogue_track(shots)
        if dialogue_track.cues:
            tracks.append(dialogue_track)

        # Create music track
        music_track = self._create_music_track(shots, scene_mood)
        tracks.append(music_track)

        # Create ambient track
        ambient_track = self._create_ambient_track(shots)
        tracks.append(ambient_track)

        # Create SFX track
        sfx_track = self._create_sfx_track(shots)
        if sfx_track.cues:
            tracks.append(sfx_track)

        # Calculate total duration
        total_duration = sum(shot.get("duration", 3.0) for shot in shots)

        return AudioMix(
            sequence_id=str(uuid.uuid4()),
            tracks=tracks,
            master_volume=1.0,
            duration=total_duration
        )

    def _create_dialogue_track(self, shots: List[Dict[str, Any]]) -> AudioTrack:
        """Create dialogue track from shots"""
        cues = []
        current_time = 0.0

        for shot in shots:
            dialogue = shot.get("dialogue")
            if dialogue:
                character = shot.get("characters", ["Character"])[0]

                cue = DialogueCue(
                    id=str(uuid.uuid4()),
                    audio_type=AudioType.DIALOGUE,
                    description=f"{character} dialogue",
                    start_time=current_time + 0.5,  # Small delay for visual sync
                    duration=self._estimate_dialogue_duration(dialogue),
                    character=character,
                    text=dialogue,
                    emotion=shot.get("emotion", "neutral"),
                    prompt=f"Voice: {character} saying '{dialogue}' with {shot.get('emotion', 'neutral')} emotion"
                )
                cues.append(cue)

            current_time += shot.get("duration", 3.0)

        return AudioTrack(
            id=str(uuid.uuid4()),
            name="Dialogue",
            track_type=AudioType.DIALOGUE,
            cues=cues,
            volume=1.0
        )

    def _estimate_dialogue_duration(self, text: str) -> float:
        """Estimate duration for dialogue"""
        word_count = len(text.split())
        # Average speaking rate: ~150 words per minute
        return max(1.0, (word_count / 150) * 60)

    def _create_music_track(
        self,
        shots: List[Dict[str, Any]],
        scene_mood: str
    ) -> AudioTrack:
        """Create music track for the scene"""
        total_duration = sum(shot.get("duration", 3.0) for shot in shots)

        # Determine music mood
        mood = self._mood_from_string(scene_mood)
        template = self.music_templates.get(mood, self.music_templates[MusicMood.DRAMATIC])

        # Create main music cue
        music_cue = MusicCue(
            id=str(uuid.uuid4()),
            audio_type=AudioType.MUSIC,
            description=f"{mood.value} music",
            start_time=0.0,
            duration=total_duration,
            fade_in=2.0,
            fade_out=2.0,
            volume=0.3,  # Background level
            mood=mood,
            tempo=template["tempo"],
            instruments=template["instruments"],
            prompt=f"Background music: {mood.value}, {template['tempo']} tempo, {', '.join(template['instruments'])}"
        )

        return AudioTrack(
            id=str(uuid.uuid4()),
            name="Music",
            track_type=AudioType.MUSIC,
            cues=[music_cue],
            volume=0.5
        )

    def _mood_from_string(self, mood_str: str) -> MusicMood:
        """Convert mood string to MusicMood enum"""
        mood_map = {
            "tense": MusicMood.TENSE,
            "romantic": MusicMood.ROMANTIC,
            "action": MusicMood.ACTION,
            "sad": MusicMood.SAD,
            "melancholy": MusicMood.SAD,
            "happy": MusicMood.HAPPY,
            "comedic": MusicMood.COMEDIC,
            "mysterious": MusicMood.MYSTERIOUS,
            "epic": MusicMood.EPIC,
            "dramatic": MusicMood.DRAMATIC,
            "peaceful": MusicMood.PEACEFUL,
        }
        return mood_map.get(mood_str.lower(), MusicMood.DRAMATIC)

    def _create_ambient_track(self, shots: List[Dict[str, Any]]) -> AudioTrack:
        """Create ambient/atmosphere track"""
        total_duration = sum(shot.get("duration", 3.0) for shot in shots)

        # Determine environment from first shot
        first_shot = shots[0] if shots else {}
        location = first_shot.get("location", "interior")
        time_of_day = first_shot.get("time_of_day", "day")

        # Create ambient based on location
        if "ext" in location.lower() or "outside" in location.lower():
            if "night" in time_of_day.lower():
                elements = ["crickets", "distant traffic", "wind"]
            else:
                elements = ["birds", "wind", "distant traffic"]
        else:
            elements = ["room tone", "air conditioning", "distant activity"]

        ambient_cue = AmbientCue(
            id=str(uuid.uuid4()),
            audio_type=AudioType.AMBIENT,
            description=f"Ambient: {location}",
            start_time=0.0,
            duration=total_duration,
            fade_in=1.0,
            fade_out=1.0,
            volume=0.2,
            environment=location,
            elements=elements,
            prompt=f"Ambient atmosphere: {location}, {', '.join(elements)}"
        )

        return AudioTrack(
            id=str(uuid.uuid4()),
            name="Ambient",
            track_type=AudioType.AMBIENT,
            cues=[ambient_cue],
            volume=0.4
        )

    def _create_sfx_track(self, shots: List[Dict[str, Any]]) -> AudioTrack:
        """Create sound effects track from action descriptions"""
        cues = []
        current_time = 0.0

        for shot in shots:
            action = shot.get("action", "")
            sfx_cues = self._extract_sfx_from_action(action, current_time)
            cues.extend(sfx_cues)
            current_time += shot.get("duration", 3.0)

        return AudioTrack(
            id=str(uuid.uuid4()),
            name="Sound Effects",
            track_type=AudioType.SOUND_EFFECT,
            cues=cues,
            volume=0.8
        )

    def _extract_sfx_from_action(
        self,
        action: str,
        start_time: float
    ) -> List[SoundEffectCue]:
        """Extract sound effect cues from action description"""
        cues = []
        action_lower = action.lower()

        # Check for common sound-producing actions
        sfx_patterns = [
            (["opens door", "door opens"], "door_open", 0.5),
            (["closes door", "door closes", "slams door"], "door_close", 0.5),
            (["walks", "steps", "footsteps"], "footsteps", 2.0),
            (["punches", "hits", "strikes"], "impact", 0.3),
            (["car", "drives", "vehicle"], "car", 3.0),
            (["phone", "rings", "buzzes"], "phone", 1.5),
            (["glass", "breaks", "shatters"], "glass_break", 1.0),
            (["gun", "shoots", "fires"], "gunshot", 0.5),
            (["thunder", "lightning"], "thunder", 3.0),
            (["rain", "raining"], "rain", 5.0),
        ]

        for patterns, sfx_name, duration in sfx_patterns:
            if any(pattern in action_lower for pattern in patterns):
                cue = SoundEffectCue(
                    id=str(uuid.uuid4()),
                    audio_type=AudioType.SOUND_EFFECT,
                    description=sfx_name,
                    start_time=start_time + 0.5,
                    duration=duration,
                    effect_name=sfx_name,
                    prompt=f"Sound effect: {sfx_name}"
                )
                cues.append(cue)

        return cues

    def adjust_music_intensity(
        self,
        audio_mix: AudioMix,
        intensity_points: List[Dict[str, Any]]
    ) -> AudioMix:
        """Adjust music intensity at specific points"""
        # Find music track
        music_track = None
        for track in audio_mix.tracks:
            if track.track_type == AudioType.MUSIC:
                music_track = track
                break

        if not music_track or not music_track.cues:
            return audio_mix

        # Add volume automation based on intensity points
        for point in intensity_points:
            time = point.get("time", 0)
            intensity = point.get("intensity", 1.0)

            # In a real implementation, this would create volume automation
            # For now, we just note the changes
            pass

        return audio_mix

    def generate_voice_over(
        self,
        text: str,
        voice_style: str = "narrator",
        start_time: float = 0.0
    ) -> DialogueCue:
        """Generate a voice-over cue"""
        return DialogueCue(
            id=str(uuid.uuid4()),
            audio_type=AudioType.VOICE_OVER,
            description="Voice over",
            start_time=start_time,
            duration=self._estimate_dialogue_duration(text),
            character="Narrator",
            text=text,
            emotion="neutral",
            voice_style=voice_style,
            prompt=f"Voice over narration: '{text}' in {voice_style} style"
        )

    def export_audio_plan(self, audio_mix: AudioMix) -> Dict[str, Any]:
        """Export audio plan as dictionary"""
        return {
            "sequence_id": audio_mix.sequence_id,
            "duration": audio_mix.duration,
            "master_volume": audio_mix.master_volume,
            "tracks": [
                {
                    "id": track.id,
                    "name": track.name,
                    "type": track.track_type.value,
                    "volume": track.volume,
                    "muted": track.muted,
                    "cues": [
                        {
                            "id": cue.id,
                            "type": cue.audio_type.value,
                            "description": cue.description,
                            "start_time": cue.start_time,
                            "duration": cue.duration,
                            "volume": cue.volume,
                            "prompt": cue.prompt,
                        }
                        for cue in track.cues
                    ]
                }
                for track in audio_mix.tracks
            ]
        }

    async def generate_audio_file(self, cue: AudioCue) -> Optional[str]:
        """Generate actual audio file for a cue"""
        if not self.ai_client:
            return None

        # Use AI to generate audio based on cue type and prompt
        # This would integrate with audio generation APIs
        # Return path to generated file
        return None


# Convenience function
def create_audio_plan(shots: List[Dict[str, Any]], mood: str = "neutral") -> AudioMix:
    """Create an audio plan for shots"""
    controller = AudioDirectionController()
    return controller.create_audio_plan(shots, mood)
