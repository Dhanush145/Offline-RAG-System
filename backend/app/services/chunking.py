
import re
from statistics import median


# ==========================================================
# 1. TEXT NORMALIZATION
# ==========================================================

def normalize_text(text: str) -> str:
    """Remove unnecessary whitespace from text."""
    return re.sub(r"\s+", " ", text).strip()


def extract_paragraphs(text: str) -> list[str]:
    """Split plain text into paragraphs."""
    paragraphs = []

    for paragraph in re.split(r"\n\s*\n", text):
        paragraph = normalize_text(paragraph)

        if paragraph:
            paragraphs.append(paragraph)

    return paragraphs


# ==========================================================
# 2. HEADING PATTERNS
# ==========================================================

CHAPTER_PATTERN = re.compile(
    r"^CHAPTER\s+[\w.-]+$",
    re.IGNORECASE
)

NUMBERED_SECTION_PATTERN = re.compile(
    r"^\d+(?:\.\d+)+\s+[A-Z].{0,100}$"
)

SOLUTION_PATTERN = re.compile(
    r"^(solution|answer)\s*:",
    re.IGNORECASE
)

NUMBERED_QUESTION_PATTERN = re.compile(
    r"^\d+[.)]\s+"
)


# ==========================================================
# 3. HEADING DETECTION
# ==========================================================


def is_heading_block(
    block: dict,
    body_font_size=None
) -> bool:

    text = normalize_text(block.get("text", ""))

    if not text:
        return False

    if len(text) > 120 or len(text.split()) > 14:
        return False

    # Exclude solutions and answers.
    if SOLUTION_PATTERN.match(text):
        return False

    # DOCX heading styles.
    if block.get("is_heading"):
        return True

    style = block.get("style", "")

    if style and style.lower().startswith("heading"):
        return True

    # Explicit chapter heading.
    if CHAPTER_PATTERN.match(text):
        return True

    # Ignore ordinary numbered questions.
    if NUMBERED_QUESTION_PATTERN.match(text):
        return False

    # Numbered section headings.
    if NUMBERED_SECTION_PATTERN.match(text):
        return True

    font_size = block.get("font_size")

    # Only use a clearly larger font to detect unnumbered PDF titles.
    if (
        font_size is not None
        and body_font_size is not None
        and font_size >= body_font_size * 1.3
        and len(text.split()) <= 10
    ):
        return True

    # Do not classify every short bold or uppercase block
    # as a heading. This prevents alphabetical index entries
    # from becoming headings.

    return False

#==========================================================
# index page
#==========================================================


def is_index_page(blocks: list[dict]) -> bool:
    """
    Detect alphabetical index pages using common
    index-title and page-reference patterns.
    """

    page_text = " ".join(
        normalize_text(block.get("text", ""))
        for block in blocks
    )

    # Look for a standalone Index title.
    has_index_title = bool(
        re.search(
            r"\bIndex(?:\s+\d+)?\b",
            page_text,
            re.IGNORECASE
        )
    )

    # Count blocks containing alphabetical entries
    # followed by textbook page references.
    reference_blocks = sum(
        bool(
            re.search(
                r"\b[A-Za-z][A-Za-z’'-]*(?:\s+[A-Za-z][A-Za-z’'-]*){0,3}\s+\d{1,4}\b",
                normalize_text(block.get("text", ""))
            )
        )
        for block in blocks
    )

    return has_index_title and reference_blocks >= 5


# ==========================================================
# 4. PDF READING ORDER
# ==========================================================

def order_pdf_blocks(blocks: list[dict]) -> list[dict]:
    """
    Approximate PDF reading order.

    Supports common single-column and two-column layouts.

    Important:
    A block near the top of a page is not automatically
    a page heading. It might be continuation text from
    the previous page.
    """

    if not blocks:
        return []

    page_height = next(
        (
            block.get("page_height")
            for block in blocks
            if block.get("page_height")
        ),
        792
    )

    top_limit = page_height * 0.24

    top_blocks = []
    body_blocks = []

    # Separate genuine page titles from body content.
    for block in blocks:

        bbox = block.get("bbox")

        if not bbox:
            body_blocks.append(block)
            continue

        y0 = bbox[1]

        text = normalize_text(block.get("text", ""))
        font_size = block.get("font_size")

        is_page_heading = (
            CHAPTER_PATTERN.match(text) is not None
            or (
                font_size is not None
                and font_size >= 16
                and len(text.split()) <= 10
            )
        )

        if y0 < top_limit and is_page_heading:
            top_blocks.append(block)
        else:
            body_blocks.append(block)

    # Sort page headings from top to bottom.
    top_blocks.sort(
        key=lambda block: (
            block.get("bbox", (0, 0, 0, 0))[1],
            block.get("bbox", (0, 0, 0, 0))[0]
        )
    )

    # Separate blocks with and without coordinates.
    positioned = [
        block for block in body_blocks
        if block.get("bbox")
    ]

    unpositioned = [
        block for block in body_blocks
        if not block.get("bbox")
    ]

    # Sort by horizontal position.
    positioned.sort(
        key=lambda block: block["bbox"][0]
    )

    # Group blocks into columns.
    columns = []

    for block in positioned:

        x0 = block["bbox"][0]

        if not columns:
            columns.append([block])
            continue

        previous_x = sum(
            item["bbox"][0]
            for item in columns[-1]
        ) / len(columns[-1])

        if abs(x0 - previous_x) <= 100:
            columns[-1].append(block)
        else:
            columns.append([block])

    # Read each column from top to bottom.
    ordered_body = []

    for column in columns:

        column.sort(
            key=lambda block: block["bbox"][1]
        )

        ordered_body.extend(column)

    ordered_body.extend(unpositioned)

    return top_blocks + ordered_body


# ==========================================================
# 5. DOCUMENT STRUCTURE EXTRACTION
# ==========================================================

def extract_document_blocks(
    pages: list[dict]
) -> list[dict]:
    """
    Convert extracted document pages into heading-aware
    sections.

    Supports:
    - PDF blocks with layout metadata
    - DOCX blocks with heading styles
    - Plain text fallback
    """

    document_blocks = []
    current_heading = None

    for page_data in pages:

        page_number = page_data.get("page")
        raw_blocks = page_data.get("blocks")

        if raw_blocks:

            # Handle alphabetical index pages separately.
            if is_index_page(raw_blocks):

                index_paragraphs = [
                    normalize_text(block.get("text", ""))
                    for block in raw_blocks
                    if normalize_text(block.get("text", ""))
                ]

                if index_paragraphs:
                    document_blocks.append({
                        "page": page_number,
                        "heading": "Index",
                        "paragraphs": index_paragraphs
                    })

                continue
            
            # Apply PDF reading order when PDF metadata exists.
            if any(
                block.get("source") == "pdf_text"
                for block in raw_blocks
            ):
                raw_blocks = order_pdf_blocks(raw_blocks)

            # Estimate the normal body font size.
            font_sizes = [
                block["font_size"]
                for block in raw_blocks
                if block.get("font_size") is not None
                and len(block.get("text", "").split()) >= 4
            ]

            body_font_size = (
                median(font_sizes)
                if font_sizes
                else None
            )

            paragraphs = []

            def save_section():

                if paragraphs:

                    document_blocks.append({
                        "page": page_number,
                        "heading": current_heading,
                        "paragraphs": list(paragraphs)
                    })

                    paragraphs.clear()

            for block in raw_blocks:

                text = normalize_text(
                    block.get("text", "")
                )

                if not text:
                    continue

                if is_heading_block(
                    block,
                    body_font_size
                ):

                    save_section()

                    # Combine chapter number and chapter title.
                    if (
                        current_heading
                        and CHAPTER_PATTERN.match(current_heading)
                        and block.get("font_size") is not None
                    ):
                        current_heading = (
                            current_heading + " - " + text
                        )
                    else:
                        current_heading = text

                else:
                    paragraphs.append(text)

            save_section()

        else:

            # Plain text fallback.
            paragraphs = extract_paragraphs(
                page_data.get("text", "")
            )

            if paragraphs:

                document_blocks.append({
                    "page": page_number,
                    "heading": current_heading,
                    "paragraphs": paragraphs
                })

    return document_blocks


# ==========================================================
# 6. SPLIT LONG TEXT INTO WINDOWS
# ==========================================================

def split_into_windows(
    text: str,
    chunk_size: int,
    overlap: int
) -> list[str]:
    """
    Split a long paragraph into overlapping chunks.

    Splitting happens at word boundaries.
    """

    words = text.split()

    chunks = []
    current_words = []
    current_length = 0

    for word in words:

        added_length = len(word) + (
            1 if current_words else 0
        )

        if (
            current_length + added_length > chunk_size
            and current_words
        ):

            chunks.append(
                " ".join(current_words)
            )

            # Preserve previous words as overlap.
            overlap_words = []
            overlap_length = 0

            for previous_word in reversed(current_words):

                extra_length = len(previous_word) + 1

                if overlap_length + extra_length > overlap:
                    break

                overlap_words.insert(0, previous_word)
                overlap_length += extra_length

            current_words = overlap_words

            current_length = len(
                " ".join(current_words)
            )

        current_words.append(word)

        current_length += len(word) + (
            1 if len(current_words) > 1 else 0
        )

    if current_words:
        chunks.append(
            " ".join(current_words)
        )

    return chunks


# ==========================================================
# 7. PARAGRAPH-AWARE CHUNKING
# ==========================================================

def chunk_paragraphs(
    paragraphs: list[str],
    chunk_size: int,
    overlap: int
) -> list[str]:
    """
    Combine related paragraphs without exceeding the
    target chunk size.

    Long paragraphs are split into overlapping windows.
    """

    chunks = []
    current_text = ""

    for paragraph in paragraphs:

        paragraph = normalize_text(paragraph)

        if not paragraph:
            continue

        # Handle paragraphs larger than the chunk size.
        if len(paragraph) > chunk_size:

            if current_text:
                chunks.append(current_text)
                current_text = ""

            chunks.extend(
                split_into_windows(
                    paragraph,
                    chunk_size,
                    overlap
                )
            )

            continue

        candidate = (
            current_text + "\n\n" + paragraph
            if current_text
            else paragraph
        )

        if len(candidate) <= chunk_size:

            current_text = candidate

        else:

            if current_text:
                chunks.append(current_text)

            # Extract overlap from the previous chunk.
            overlap_text = ""

            if current_text and overlap > 0:

                words = current_text.split()

                overlap_words = []
                overlap_length = 0

                for word in reversed(words):

                    extra = len(word) + 1

                    if overlap_length + extra > overlap:
                        break

                    overlap_words.insert(0, word)
                    overlap_length += extra

                overlap_text = " ".join(
                    overlap_words
                )

            candidate = (
                overlap_text + "\n\n" + paragraph
                if overlap_text
                else paragraph
            )

            if len(candidate) <= chunk_size:
                current_text = candidate
            else:
                current_text = paragraph

    if current_text:
        chunks.append(current_text)

    return chunks


# ==========================================================
# 8. PUBLIC CHUNKING FUNCTION
# ==========================================================

def split_text_into_chunks(
    pages: list[dict],
    chunk_size: int = 800,
    overlap: int = 150
) -> list[dict]:
    """
    Main chunking function.

    Input:
        Extracted document pages.

    Output:
        List of chunks with page and section metadata.
    """

    if chunk_size <= 0:
        raise ValueError(
            "chunk_size must be positive"
        )

    if overlap < 0 or overlap >= chunk_size:
        raise ValueError(
            "overlap must be non-negative "
            "and smaller than chunk_size"
        )

    sections = extract_document_blocks(pages)

    all_chunks = []
    chunk_id = 0

    for section in sections:

        text_chunks = chunk_paragraphs(
            section["paragraphs"],
            chunk_size,
            overlap
        )

        for text in text_chunks:

            all_chunks.append({

                "chunk_id": chunk_id,

                "page": section["page"],

                "section": section["heading"],

                "section_title": section["heading"],

                "subsection": None,

                "text": text,

                "start_char": None,

                "end_char": None

            })

            chunk_id += 1

    return all_chunks
