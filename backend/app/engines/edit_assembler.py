"""Edit Assembly System - Assembles generated shots into coherent sequences"""
from typing import List, Dict, Any, Optional, Tuple
from dataclasses import dataclass, field
from enum import Enum
import uuid


class TransitionType(str, Enum):
    """Types of transitions"""
    CUT = "cut"
    DISSOLVE = "dissolve"
    FADE = "fade"
    WIPE = "wipe"
    IRIS = "iris"
    PUSH = "push"
    SLIDE = "slide"


class ExportFormat(str, Enum):
    """Export formats"""
    MP4 = "mp4"
    MOV = "mov"
    WEBM = "webm"
    PREMIERE_XML = "premiere_xml"
    FINAL_CUT_XML = "final_cut_xml"
    DAVINCI_EDL = "davinci_edl"


@dataclass
class TimelineClip:
    """A clip on the timeline"""
    id: str
    shot_id: str
    track: int

    # Media
    media_path: str
    duration: float

    # Timeline position
    in_point: float  # Where clip starts in timeline
    out_point: float  # Where clip ends in timeline
    source_in: float = 0.0  # Where to start in source
    source_out: float = 0.0  # Where to end in source

    # Effects
    transition_in: Optional[TransitionType] = None
    transition_in_duration: float = 0.0
    transition_out: Optional[TransitionType] = None
    transition_out_duration: float = 0.0

    # Adjustments
    speed: float = 1.0
    opacity: float = 1.0
    volume: float = 1.0

    # Position/Scale (for compositing)
    position: Tuple[float, float] = (0.0, 0.0)
    scale: float = 1.0
    rotation: float = 0.0


@dataclass
class TimelineTrack:
    """A track on the timeline"""
    id: str
    name: str
    track_type: str  # video, audio
    track_index: int
    clips: List[TimelineClip]
    muted: bool = False
    locked: bool = False


@dataclass
class Timeline:
    """Complete timeline/sequence"""
    id: str
    name: str
    duration: float
    frame_rate: float
    resolution: Tuple[int, int]
    tracks: List[TimelineTrack]

    # Markers
    markers: List[Dict[str, Any]] = field(default_factory=list)

    # Metadata
    created_at: str = ""
    modified_at: str = ""


@dataclass
class AssemblyResult:
    """Result of assembly operation"""
    success: bool
    timeline: Timeline
    output_path: Optional[str]
    errors: List[str]
    warnings: List[str]


class EditAssemblySystem:
    """Assembles shots into editable sequences"""

    def __init__(self):
        self.default_fps = 24.0
        self.default_resolution = (1920, 1080)

    def create_timeline(
        self,
        name: str,
        fps: float = None,
        resolution: Tuple[int, int] = None
    ) -> Timeline:
        """Create a new timeline"""
        return Timeline(
            id=str(uuid.uuid4()),
            name=name,
            duration=0.0,
            frame_rate=fps or self.default_fps,
            resolution=resolution or self.default_resolution,
            tracks=[]
        )

    def assemble_sequence(
        self,
        shots: List[Dict[str, Any]],
        sequence_name: str = "Sequence",
        add_transitions: bool = True
    ) -> AssemblyResult:
        """Assemble shots into a sequence"""
        errors = []
        warnings = []

        # Create timeline
        timeline = self.create_timeline(sequence_name)

        # Create video track
        video_track = TimelineTrack(
            id=str(uuid.uuid4()),
            name="Video 1",
            track_type="video",
            track_index=0,
            clips=[]
        )

        # Create audio track
        audio_track = TimelineTrack(
            id=str(uuid.uuid4()),
            name="Audio 1",
            track_type="audio",
            track_index=0,
            clips=[]
        )

        # Add shots to timeline
        current_time = 0.0

        for i, shot in enumerate(shots):
            if not shot.get("generated_video_url"):
                warnings.append(f"Shot {i+1} has no generated video")
                continue

            duration = shot.get("duration", 3.0)

            # Create video clip
            video_clip = TimelineClip(
                id=str(uuid.uuid4()),
                shot_id=shot.get("id", ""),
                track=0,
                media_path=shot.get("generated_video_url", ""),
                duration=duration,
                in_point=current_time,
                out_point=current_time + duration,
                source_out=duration
            )

            # Add transition
            if add_transitions and i > 0:
                transition_type = self._determine_transition(
                    shots[i-1],
                    shot
                )
                video_clip.transition_in = transition_type
                video_clip.transition_in_duration = 0.5 if transition_type != TransitionType.CUT else 0.0

            video_track.clips.append(video_clip)

            # Add audio clip if available
            if shot.get("generated_audio_url"):
                audio_clip = TimelineClip(
                    id=str(uuid.uuid4()),
                    shot_id=shot.get("id", ""),
                    track=0,
                    media_path=shot.get("generated_audio_url", ""),
                    duration=duration,
                    in_point=current_time,
                    out_point=current_time + duration,
                    source_out=duration
                )
                audio_track.clips.append(audio_clip)

            current_time += duration

        # Add tracks to timeline
        timeline.tracks = [video_track, audio_track]
        timeline.duration = current_time

        return AssemblyResult(
            success=len(errors) == 0,
            timeline=timeline,
            output_path=None,
            errors=errors,
            warnings=warnings
        )

    def _determine_transition(
        self,
        shot_a: Dict[str, Any],
        shot_b: Dict[str, Any]
    ) -> TransitionType:
        """Determine appropriate transition between shots"""
        # Get explicit transition
        explicit = shot_a.get("transition_type", "cut")
        if explicit != "cut":
            return TransitionType(explicit)

        # Scene change typically uses dissolve
        if shot_a.get("scene_id") != shot_b.get("scene_id"):
            return TransitionType.DISSOLVE

        # Time jump uses fade
        time_a = shot_a.get("time_of_day", "")
        time_b = shot_b.get("time_of_day", "")
        if time_a != time_b:
            return TransitionType.FADE

        return TransitionType.CUT

    def add_shot_to_timeline(
        self,
        timeline: Timeline,
        shot: Dict[str, Any],
        track_index: int = 0,
        position: Optional[float] = None
    ) -> Timeline:
        """Add a shot to an existing timeline"""
        # Find or create track
        video_track = None
        for track in timeline.tracks:
            if track.track_type == "video" and track.track_index == track_index:
                video_track = track
                break

        if not video_track:
            video_track = TimelineTrack(
                id=str(uuid.uuid4()),
                name=f"Video {track_index + 1}",
                track_type="video",
                track_index=track_index,
                clips=[]
            )
            timeline.tracks.append(video_track)

        # Determine position
        if position is None:
            if video_track.clips:
                position = max(clip.out_point for clip in video_track.clips)
            else:
                position = 0.0

        duration = shot.get("duration", 3.0)

        # Create clip
        clip = TimelineClip(
            id=str(uuid.uuid4()),
            shot_id=shot.get("id", ""),
            track=track_index,
            media_path=shot.get("generated_video_url", ""),
            duration=duration,
            in_point=position,
            out_point=position + duration,
            source_out=duration
        )

        video_track.clips.append(clip)
        timeline.duration = max(timeline.duration, position + duration)

        return timeline

    def reorder_clips(
        self,
        timeline: Timeline,
        track_index: int,
        new_order: List[str]  # List of clip IDs
    ) -> Timeline:
        """Reorder clips on a track"""
        # Find track
        track = None
        for t in timeline.tracks:
            if t.track_index == track_index and t.track_type == "video":
                track = t
                break

        if not track:
            return timeline

        # Create clip map
        clip_map = {clip.id: clip for clip in track.clips}

        # Reorder
        new_clips = []
        current_time = 0.0

        for clip_id in new_order:
            if clip_id in clip_map:
                clip = clip_map[clip_id]
                clip.in_point = current_time
                clip.out_point = current_time + clip.duration
                new_clips.append(clip)
                current_time += clip.duration

        track.clips = new_clips
        timeline.duration = current_time

        return timeline

    def trim_clip(
        self,
        timeline: Timeline,
        clip_id: str,
        new_in: Optional[float] = None,
        new_out: Optional[float] = None
    ) -> Timeline:
        """Trim a clip's in/out points"""
        for track in timeline.tracks:
            for clip in track.clips:
                if clip.id == clip_id:
                    if new_in is not None:
                        clip.source_in = new_in
                    if new_out is not None:
                        clip.source_out = new_out
                        clip.duration = new_out - clip.source_in

                    # Recalculate timeline positions
                    self._recalculate_positions(track)
                    self._update_timeline_duration(timeline)
                    return timeline

        return timeline

    def _recalculate_positions(self, track: TimelineTrack) -> None:
        """Recalculate clip positions after changes"""
        current_time = 0.0
        for clip in track.clips:
            clip.in_point = current_time
            clip.out_point = current_time + clip.duration
            current_time = clip.out_point

    def _update_timeline_duration(self, timeline: Timeline) -> None:
        """Update timeline duration based on clips"""
        max_duration = 0.0
        for track in timeline.tracks:
            if track.clips:
                track_duration = max(clip.out_point for clip in track.clips)
                max_duration = max(max_duration, track_duration)
        timeline.duration = max_duration

    def add_transition(
        self,
        timeline: Timeline,
        clip_id: str,
        transition_type: TransitionType,
        duration: float = 0.5,
        position: str = "in"  # "in" or "out"
    ) -> Timeline:
        """Add a transition to a clip"""
        for track in timeline.tracks:
            for clip in track.clips:
                if clip.id == clip_id:
                    if position == "in":
                        clip.transition_in = transition_type
                        clip.transition_in_duration = duration
                    else:
                        clip.transition_out = transition_type
                        clip.transition_out_duration = duration
                    return timeline

        return timeline

    def add_marker(
        self,
        timeline: Timeline,
        time: float,
        name: str,
        color: str = "blue",
        notes: str = ""
    ) -> Timeline:
        """Add a marker to the timeline"""
        marker = {
            "id": str(uuid.uuid4()),
            "time": time,
            "name": name,
            "color": color,
            "notes": notes
        }
        timeline.markers.append(marker)
        return timeline

    def export_timeline(
        self,
        timeline: Timeline,
        format: ExportFormat,
        output_path: str
    ) -> Dict[str, Any]:
        """Export timeline to various formats"""
        if format == ExportFormat.PREMIERE_XML:
            return self._export_premiere_xml(timeline, output_path)
        elif format == ExportFormat.FINAL_CUT_XML:
            return self._export_final_cut_xml(timeline, output_path)
        elif format == ExportFormat.DAVINCI_EDL:
            return self._export_edl(timeline, output_path)
        else:
            return self._export_video(timeline, format, output_path)

    def _export_premiere_xml(
        self,
        timeline: Timeline,
        output_path: str
    ) -> Dict[str, Any]:
        """Export to Adobe Premiere XML format"""
        xml_content = f'''<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE xmeml>
<xmeml version="5">
    <sequence>
        <name>{timeline.name}</name>
        <duration>{int(timeline.duration * timeline.frame_rate)}</duration>
        <rate>
            <timebase>{int(timeline.frame_rate)}</timebase>
        </rate>
        <media>
            <video>
'''

        # Add video tracks
        for track in timeline.tracks:
            if track.track_type == "video":
                xml_content += f'''                <track>
'''
                for clip in track.clips:
                    start_frame = int(clip.in_point * timeline.frame_rate)
                    end_frame = int(clip.out_point * timeline.frame_rate)
                    xml_content += f'''                    <clipitem>
                        <name>{clip.shot_id}</name>
                        <start>{start_frame}</start>
                        <end>{end_frame}</end>
                        <file>
                            <pathurl>file://{clip.media_path}</pathurl>
                        </file>
                    </clipitem>
'''
                xml_content += '''                </track>
'''

        xml_content += '''            </video>
        </media>
    </sequence>
</xmeml>'''

        # Write file
        with open(output_path, 'w') as f:
            f.write(xml_content)

        return {
            "success": True,
            "format": "premiere_xml",
            "path": output_path
        }

    def _export_final_cut_xml(
        self,
        timeline: Timeline,
        output_path: str
    ) -> Dict[str, Any]:
        """Export to Final Cut Pro XML format"""
        # Similar to Premiere but with FCPXML format
        xml_content = f'''<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE fcpxml>
<fcpxml version="1.9">
    <library>
        <event name="{timeline.name}">
            <project name="{timeline.name}">
                <sequence duration="{timeline.duration}s" format="r1">
                    <spine>
'''

        for track in timeline.tracks:
            if track.track_type == "video":
                for clip in track.clips:
                    xml_content += f'''                        <clip name="{clip.shot_id}" duration="{clip.duration}s" start="{clip.in_point}s">
                            <video ref="{clip.media_path}"/>
                        </clip>
'''

        xml_content += '''                    </spine>
                </sequence>
            </project>
        </event>
    </library>
</fcpxml>'''

        with open(output_path, 'w') as f:
            f.write(xml_content)

        return {
            "success": True,
            "format": "final_cut_xml",
            "path": output_path
        }

    def _export_edl(
        self,
        timeline: Timeline,
        output_path: str
    ) -> Dict[str, Any]:
        """Export to EDL format for DaVinci Resolve"""
        edl_content = f"TITLE: {timeline.name}\n"
        edl_content += f"FCM: NON-DROP FRAME\n\n"

        edit_number = 1
        for track in timeline.tracks:
            if track.track_type == "video":
                for clip in track.clips:
                    # Convert to timecode
                    src_in = self._frames_to_timecode(
                        int(clip.source_in * timeline.frame_rate),
                        timeline.frame_rate
                    )
                    src_out = self._frames_to_timecode(
                        int(clip.source_out * timeline.frame_rate),
                        timeline.frame_rate
                    )
                    rec_in = self._frames_to_timecode(
                        int(clip.in_point * timeline.frame_rate),
                        timeline.frame_rate
                    )
                    rec_out = self._frames_to_timecode(
                        int(clip.out_point * timeline.frame_rate),
                        timeline.frame_rate
                    )

                    edl_content += f"{edit_number:03d}  AX       V     C        "
                    edl_content += f"{src_in} {src_out} {rec_in} {rec_out}\n"
                    edl_content += f"* FROM CLIP NAME: {clip.shot_id}\n\n"

                    edit_number += 1

        with open(output_path, 'w') as f:
            f.write(edl_content)

        return {
            "success": True,
            "format": "edl",
            "path": output_path
        }

    def _frames_to_timecode(self, frames: int, fps: float) -> str:
        """Convert frame count to timecode string"""
        total_seconds = frames / fps
        hours = int(total_seconds // 3600)
        minutes = int((total_seconds % 3600) // 60)
        seconds = int(total_seconds % 60)
        remaining_frames = int((total_seconds % 1) * fps)

        return f"{hours:02d}:{minutes:02d}:{seconds:02d}:{remaining_frames:02d}"

    def _export_video(
        self,
        timeline: Timeline,
        format: ExportFormat,
        output_path: str
    ) -> Dict[str, Any]:
        """Export to video file"""
        # In a real implementation, this would use moviepy or ffmpeg
        # to render the timeline to a video file

        return {
            "success": True,
            "format": format.value,
            "path": output_path,
            "note": "Video rendering would be performed here"
        }

    def get_timeline_info(self, timeline: Timeline) -> Dict[str, Any]:
        """Get timeline information summary"""
        clip_count = sum(len(track.clips) for track in timeline.tracks)
        video_tracks = sum(1 for t in timeline.tracks if t.track_type == "video")
        audio_tracks = sum(1 for t in timeline.tracks if t.track_type == "audio")

        return {
            "id": timeline.id,
            "name": timeline.name,
            "duration": timeline.duration,
            "duration_timecode": self._frames_to_timecode(
                int(timeline.duration * timeline.frame_rate),
                timeline.frame_rate
            ),
            "frame_rate": timeline.frame_rate,
            "resolution": f"{timeline.resolution[0]}x{timeline.resolution[1]}",
            "clip_count": clip_count,
            "video_tracks": video_tracks,
            "audio_tracks": audio_tracks,
            "marker_count": len(timeline.markers)
        }


# Convenience functions
def assemble_shots(shots: List[Dict[str, Any]], name: str = "Sequence") -> AssemblyResult:
    """Assemble shots into a sequence"""
    assembler = EditAssemblySystem()
    return assembler.assemble_sequence(shots, name)


def create_timeline(name: str) -> Timeline:
    """Create a new timeline"""
    assembler = EditAssemblySystem()
    return assembler.create_timeline(name)
