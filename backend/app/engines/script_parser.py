"""Script Parsing Engine - Parses screenplay formats into structured data"""
import re
from typing import List, Dict, Any, Optional
from dataclasses import dataclass, field
from enum import Enum
import PyPDF2
from io import BytesIO


class ElementType(str, Enum):
    """Screenplay element types"""
    SCENE_HEADING = "scene_heading"
    ACTION = "action"
    CHARACTER = "character"
    DIALOGUE = "dialogue"
    PARENTHETICAL = "parenthetical"
    TRANSITION = "transition"
    SHOT = "shot"
    NOTE = "note"
    SECTION = "section"
    SYNOPSIS = "synopsis"
    CENTERED = "centered"


@dataclass
class ScriptElement:
    """A single element in a screenplay"""
    element_type: ElementType
    content: str
    line_number: int
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class SceneHeading:
    """Parsed scene heading"""
    full_text: str
    int_ext: str  # INT, EXT, INT/EXT
    location: str
    time_of_day: str
    scene_number: Optional[str] = None


@dataclass
class DialogueBlock:
    """A block of dialogue with character and parentheticals"""
    character: str
    dialogue: str
    parentheticals: List[str] = field(default_factory=list)
    extensions: List[str] = field(default_factory=list)  # (V.O.), (O.S.), etc.


@dataclass
class ParsedScene:
    """A fully parsed scene"""
    scene_number: int
    heading: SceneHeading
    elements: List[ScriptElement]
    characters: List[str]
    dialogue_blocks: List[DialogueBlock]
    action_lines: List[str]
    camera_directions: List[str]
    duration_estimate: float  # in seconds


@dataclass
class ParsedScript:
    """A fully parsed screenplay"""
    title: str
    author: str
    scenes: List[ParsedScene]
    characters: List[str]
    total_pages: int
    format_type: str  # fountain, final_draft, pdf


class ScriptParser:
    """Parses screenplays from various formats into structured data"""

    # Fountain format patterns
    SCENE_HEADING_PATTERN = re.compile(
        r'^(?:\.)?(?P<int_ext>INT|EXT|EST|INT\.?/EXT|EXT\.?/INT|I/E)\.?\s+'
        r'(?P<location>.+?)(?:\s*[-–—]\s*(?P<time>.+?))?(?:\s*#(?P<scene_num>\d+)#)?$',
        re.IGNORECASE | re.MULTILINE
    )

    CHARACTER_PATTERN = re.compile(r'^(?P<name>[A-Z][A-Z\s\.\-\']+)(?:\s*\((?P<ext>[^)]+)\))?$')
    PARENTHETICAL_PATTERN = re.compile(r'^\(([^)]+)\)$')
    TRANSITION_PATTERN = re.compile(r'^(?:>|(?:FADE|CUT|DISSOLVE|SMASH|MATCH)\s+(?:TO|IN|OUT):?).*$', re.IGNORECASE)
    SHOT_PATTERN = re.compile(r'^(?:ANGLE ON|CLOSE ON|INSERT|POV|WIDE|ECU|CU|MS|WS|MCU|LS)\s*[:.]?\s*(.+)$', re.IGNORECASE)

    # Camera direction keywords
    CAMERA_KEYWORDS = [
        'ANGLE ON', 'CLOSE ON', 'INSERT', 'POV', 'WIDE SHOT', 'CLOSE UP', 'MEDIUM SHOT',
        'ESTABLISHING', 'AERIAL', 'TRACKING', 'PAN', 'TILT', 'DOLLY', 'CRANE', 'STEADICAM',
        'HANDHELD', 'PUSH IN', 'PULL OUT', 'RACK FOCUS', 'ECU', 'CU', 'MS', 'WS', 'MCU', 'LS',
        'TWO SHOT', 'OVER THE SHOULDER', 'OTS', 'REVERSE', 'MONTAGE'
    ]

    def __init__(self):
        self.camera_pattern = re.compile(
            r'\b(' + '|'.join(re.escape(kw) for kw in self.CAMERA_KEYWORDS) + r')\b',
            re.IGNORECASE
        )

    def parse(self, content: str, format_type: str = "auto") -> ParsedScript:
        """Parse a screenplay from string content"""
        if format_type == "auto":
            format_type = self._detect_format(content)

        if format_type == "fountain":
            return self._parse_fountain(content)
        elif format_type == "final_draft":
            return self._parse_final_draft(content)
        else:
            return self._parse_plain_text(content)

    def parse_file(self, file_path: str) -> ParsedScript:
        """Parse a screenplay from a file"""
        if file_path.lower().endswith('.pdf'):
            return self._parse_pdf(file_path)
        elif file_path.lower().endswith('.fdx'):
            with open(file_path, 'r', encoding='utf-8') as f:
                return self._parse_final_draft(f.read())
        else:  # .fountain or plain text
            with open(file_path, 'r', encoding='utf-8') as f:
                return self._parse_fountain(f.read())

    def parse_bytes(self, content: bytes, format_type: str) -> ParsedScript:
        """Parse screenplay from bytes (for file uploads)"""
        if format_type == "pdf":
            return self._parse_pdf_bytes(content)
        else:
            text = content.decode('utf-8')
            return self.parse(text, format_type)

    def _detect_format(self, content: str) -> str:
        """Detect the screenplay format"""
        if '<?xml' in content[:100] and 'FinalDraft' in content[:500]:
            return "final_draft"
        if 'Title:' in content[:500] or 'Author:' in content[:500]:
            return "fountain"
        return "plain_text"

    def _parse_fountain(self, content: str) -> ParsedScript:
        """Parse Fountain format screenplay"""
        lines = content.split('\n')

        # Extract title page
        title, author = self._extract_title_page(content)

        # Parse elements
        elements = self._tokenize_fountain(lines)

        # Group into scenes
        scenes = self._group_into_scenes(elements)

        # Extract all characters
        all_characters = self._extract_all_characters(scenes)

        return ParsedScript(
            title=title,
            author=author,
            scenes=scenes,
            characters=all_characters,
            total_pages=len(lines) // 55,  # Approximate pages
            format_type="fountain"
        )

    def _extract_title_page(self, content: str) -> tuple:
        """Extract title and author from title page"""
        title = "Untitled"
        author = "Unknown"

        title_match = re.search(r'Title:\s*(.+)', content, re.IGNORECASE)
        if title_match:
            title = title_match.group(1).strip()

        author_match = re.search(r'(?:Author|Written by):\s*(.+)', content, re.IGNORECASE)
        if author_match:
            author = author_match.group(1).strip()

        return title, author

    def _tokenize_fountain(self, lines: List[str]) -> List[ScriptElement]:
        """Tokenize Fountain format into script elements"""
        elements = []
        i = 0
        in_dialogue = False
        current_character = ""

        while i < len(lines):
            line = lines[i]
            stripped = line.strip()

            # Skip empty lines
            if not stripped:
                in_dialogue = False
                i += 1
                continue

            # Check for scene heading
            scene_match = self.SCENE_HEADING_PATTERN.match(stripped)
            if scene_match or stripped.startswith('.'):
                in_dialogue = False
                elements.append(ScriptElement(
                    element_type=ElementType.SCENE_HEADING,
                    content=stripped.lstrip('.'),
                    line_number=i + 1,
                    metadata=scene_match.groupdict() if scene_match else {}
                ))
                i += 1
                continue

            # Check for transition
            if self.TRANSITION_PATTERN.match(stripped) or stripped.endswith('TO:'):
                in_dialogue = False
                elements.append(ScriptElement(
                    element_type=ElementType.TRANSITION,
                    content=stripped.lstrip('>').strip(),
                    line_number=i + 1
                ))
                i += 1
                continue

            # Check for shot/camera direction
            shot_match = self.SHOT_PATTERN.match(stripped)
            if shot_match:
                in_dialogue = False
                elements.append(ScriptElement(
                    element_type=ElementType.SHOT,
                    content=stripped,
                    line_number=i + 1
                ))
                i += 1
                continue

            # Check for character
            char_match = self.CHARACTER_PATTERN.match(stripped)
            if char_match and stripped.isupper() and len(stripped) > 1:
                in_dialogue = True
                current_character = char_match.group('name').strip()
                ext = char_match.group('ext') or ""
                elements.append(ScriptElement(
                    element_type=ElementType.CHARACTER,
                    content=current_character,
                    line_number=i + 1,
                    metadata={'extension': ext}
                ))
                i += 1
                continue

            # Check for parenthetical
            if self.PARENTHETICAL_PATTERN.match(stripped):
                elements.append(ScriptElement(
                    element_type=ElementType.PARENTHETICAL,
                    content=stripped,
                    line_number=i + 1
                ))
                i += 1
                continue

            # Dialogue or Action
            if in_dialogue:
                elements.append(ScriptElement(
                    element_type=ElementType.DIALOGUE,
                    content=stripped,
                    line_number=i + 1,
                    metadata={'character': current_character}
                ))
            else:
                elements.append(ScriptElement(
                    element_type=ElementType.ACTION,
                    content=stripped,
                    line_number=i + 1
                ))

            i += 1

        return elements

    def _group_into_scenes(self, elements: List[ScriptElement]) -> List[ParsedScene]:
        """Group script elements into scenes"""
        scenes = []
        current_scene_elements = []
        current_heading = None
        scene_number = 0

        for element in elements:
            if element.element_type == ElementType.SCENE_HEADING:
                # Save previous scene
                if current_heading:
                    scene = self._create_parsed_scene(
                        scene_number, current_heading, current_scene_elements
                    )
                    scenes.append(scene)

                # Start new scene
                scene_number += 1
                current_heading = self._parse_scene_heading(element)
                current_scene_elements = []
            else:
                current_scene_elements.append(element)

        # Don't forget the last scene
        if current_heading:
            scene = self._create_parsed_scene(
                scene_number, current_heading, current_scene_elements
            )
            scenes.append(scene)

        return scenes

    def _parse_scene_heading(self, element: ScriptElement) -> SceneHeading:
        """Parse a scene heading element"""
        content = element.content
        metadata = element.metadata

        int_ext = metadata.get('int_ext', 'INT')
        location = metadata.get('location', content)
        time = metadata.get('time', 'DAY')
        scene_num = metadata.get('scene_num')

        # Clean up location
        location = re.sub(r'\s*[-–—]\s*\w+$', '', location).strip()

        return SceneHeading(
            full_text=content,
            int_ext=int_ext.upper(),
            location=location,
            time_of_day=time.upper() if time else 'DAY',
            scene_number=scene_num
        )

    def _create_parsed_scene(
        self,
        scene_number: int,
        heading: SceneHeading,
        elements: List[ScriptElement]
    ) -> ParsedScene:
        """Create a ParsedScene from elements"""
        characters = []
        dialogue_blocks = []
        action_lines = []
        camera_directions = []

        current_dialogue = None

        for element in elements:
            if element.element_type == ElementType.CHARACTER:
                if current_dialogue:
                    dialogue_blocks.append(current_dialogue)
                char_name = element.content
                if char_name not in characters:
                    characters.append(char_name)
                current_dialogue = DialogueBlock(
                    character=char_name,
                    dialogue="",
                    extensions=[element.metadata.get('extension', '')]
                )

            elif element.element_type == ElementType.DIALOGUE:
                if current_dialogue:
                    current_dialogue.dialogue += " " + element.content
                    current_dialogue.dialogue = current_dialogue.dialogue.strip()

            elif element.element_type == ElementType.PARENTHETICAL:
                if current_dialogue:
                    current_dialogue.parentheticals.append(element.content)

            elif element.element_type == ElementType.ACTION:
                if current_dialogue:
                    dialogue_blocks.append(current_dialogue)
                    current_dialogue = None
                action_lines.append(element.content)

                # Check for camera directions in action
                if self.camera_pattern.search(element.content):
                    camera_directions.append(element.content)

            elif element.element_type == ElementType.SHOT:
                camera_directions.append(element.content)

        if current_dialogue:
            dialogue_blocks.append(current_dialogue)

        # Estimate duration (rough calculation)
        # Action: ~3 seconds per line
        # Dialogue: word count / 150 * 60 (150 words per minute)
        duration = len(action_lines) * 3
        for db in dialogue_blocks:
            word_count = len(db.dialogue.split())
            duration += (word_count / 150) * 60

        return ParsedScene(
            scene_number=scene_number,
            heading=heading,
            elements=elements,
            characters=characters,
            dialogue_blocks=dialogue_blocks,
            action_lines=action_lines,
            camera_directions=camera_directions,
            duration_estimate=duration
        )

    def _extract_all_characters(self, scenes: List[ParsedScene]) -> List[str]:
        """Extract all unique characters from scenes"""
        all_chars = set()
        for scene in scenes:
            all_chars.update(scene.characters)
        return sorted(list(all_chars))

    def _parse_final_draft(self, content: str) -> ParsedScript:
        """Parse Final Draft XML format"""
        import xml.etree.ElementTree as ET

        root = ET.fromstring(content)

        # Extract title page info
        title = "Untitled"
        author = "Unknown"

        title_page = root.find('.//TitlePage')
        if title_page is not None:
            for content_elem in title_page.findall('.//Content'):
                for para in content_elem.findall('Paragraph'):
                    text_elem = para.find('Text')
                    if text_elem is not None and text_elem.text:
                        if 'Title' in para.get('Type', ''):
                            title = text_elem.text
                        elif 'Author' in para.get('Type', ''):
                            author = text_elem.text

        # Parse content
        elements = []
        line_num = 0

        content_elem = root.find('.//Content')
        if content_elem is not None:
            for para in content_elem.findall('Paragraph'):
                line_num += 1
                para_type = para.get('Type', 'Action')

                # Get text content
                text_parts = []
                for text in para.findall('Text'):
                    if text.text:
                        text_parts.append(text.text)
                text_content = ''.join(text_parts).strip()

                if not text_content:
                    continue

                # Map Final Draft types to our types
                type_mapping = {
                    'Scene Heading': ElementType.SCENE_HEADING,
                    'Action': ElementType.ACTION,
                    'Character': ElementType.CHARACTER,
                    'Dialogue': ElementType.DIALOGUE,
                    'Parenthetical': ElementType.PARENTHETICAL,
                    'Transition': ElementType.TRANSITION,
                    'Shot': ElementType.SHOT,
                }

                elem_type = type_mapping.get(para_type, ElementType.ACTION)
                elements.append(ScriptElement(
                    element_type=elem_type,
                    content=text_content,
                    line_number=line_num
                ))

        scenes = self._group_into_scenes(elements)
        all_characters = self._extract_all_characters(scenes)

        return ParsedScript(
            title=title,
            author=author,
            scenes=scenes,
            characters=all_characters,
            total_pages=line_num // 55,
            format_type="final_draft"
        )

    def _parse_pdf(self, file_path: str) -> ParsedScript:
        """Parse PDF screenplay"""
        with open(file_path, 'rb') as f:
            return self._parse_pdf_bytes(f.read())

    def _parse_pdf_bytes(self, content: bytes) -> ParsedScript:
        """Parse PDF from bytes"""
        pdf_file = BytesIO(content)
        reader = PyPDF2.PdfReader(pdf_file)

        text_content = []
        for page in reader.pages:
            text_content.append(page.extract_text())

        full_text = '\n'.join(text_content)

        # Parse as plain text with screenplay heuristics
        return self._parse_plain_text(full_text)

    def _parse_plain_text(self, content: str) -> ParsedScript:
        """Parse plain text as a screenplay using heuristics"""
        # Try to parse as Fountain first
        return self._parse_fountain(content)

    def extract_timing_cues(self, scene: ParsedScene) -> Dict[str, Any]:
        """Extract timing cues from a scene"""
        cues = {
            'beats': [],
            'pauses': [],
            'tempo_changes': []
        }

        # Look for timing indicators in action lines
        timing_patterns = [
            (r'\bbeat\b', 'beat'),
            (r'\bpause\b', 'pause'),
            (r'\bmoment\b', 'pause'),
            (r'\bslowly\b', 'slow'),
            (r'\bquickly\b', 'fast'),
            (r'\brapidly\b', 'fast'),
            (r'\bsuddenly\b', 'sudden'),
        ]

        for action in scene.action_lines:
            for pattern, cue_type in timing_patterns:
                if re.search(pattern, action, re.IGNORECASE):
                    cues['beats'].append({
                        'type': cue_type,
                        'context': action
                    })

        return cues

    def extract_visual_elements(self, scene: ParsedScene) -> Dict[str, List[str]]:
        """Extract visual elements from a scene"""
        visuals = {
            'props': [],
            'costumes': [],
            'lighting': [],
            'effects': []
        }

        # Patterns for visual elements
        all_text = ' '.join(scene.action_lines)

        # Look for props (objects mentioned)
        # This is simplified - a real implementation would use NLP
        prop_indicators = ['holds', 'picks up', 'puts down', 'carries', 'grabs', 'on the table']
        for indicator in prop_indicators:
            if indicator in all_text.lower():
                # Extract nearby nouns (simplified)
                visuals['props'].append(f"Prop mentioned near: {indicator}")

        # Look for lighting descriptions
        lighting_terms = ['dim', 'bright', 'sunlight', 'moonlight', 'shadows', 'dark', 'light']
        for term in lighting_terms:
            if term in all_text.lower():
                visuals['lighting'].append(term)

        return visuals


# Convenience function
def parse_script(content: str, format_type: str = "auto") -> ParsedScript:
    """Parse a screenplay from string content"""
    parser = ScriptParser()
    return parser.parse(content, format_type)
