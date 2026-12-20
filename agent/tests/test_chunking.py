from app.chunking import Chunk, chunk_document

BAKERY_DOCS = """# About us
Family-owned since 2009.

# Menu
## Breads
Sourdough every day.

## Pastries
Cinnamon rolls at 8 am and 11 am.

# Location and hours
Monday to Saturday: 7 am to 7 pm.
"""


def test_splits_by_headings_and_keeps_the_heading_path() -> None:
    assert chunk_document(BAKERY_DOCS) == [
        Chunk("About us", "Family-owned since 2009."),
        Chunk("Menu > Breads", "Sourdough every day."),
        Chunk("Menu > Pastries", "Cinnamon rolls at 8 am and 11 am."),
        Chunk("Location and hours", "Monday to Saturday: 7 am to 7 pm."),
    ]


def test_chunk_text_starts_with_its_heading_path() -> None:
    assert Chunk("Menu > Pastries", "Cinnamon rolls.").text == "Menu > Pastries\n\nCinnamon rolls."


def test_text_without_headings_is_still_chunked() -> None:
    assert chunk_document("Just a plain paragraph.") == [Chunk("", "Just a plain paragraph.")]


def test_empty_document_has_no_chunks() -> None:
    assert chunk_document("") == []
    assert chunk_document("# Only a heading\n\n") == []


def test_long_section_is_split_by_paragraphs_with_overlap() -> None:
    paragraphs = [f"Paragraph {n}. " + "x" * 50 for n in range(6)]
    document = "# FAQ\n" + "\n\n".join(paragraphs)

    chunks = chunk_document(document, max_chars=150)

    assert len(chunks) > 1
    assert all(chunk.heading == "FAQ" for chunk in chunks)
    assert all(len(chunk.content) <= 150 for chunk in chunks)
    # Each piece starts with the paragraph the previous one ended with.
    for previous, current in zip(chunks, chunks[1:]):
        assert current.content.startswith(previous.content.split("\n\n")[-1])


def test_paragraph_bigger_than_the_limit_is_cut_into_windows() -> None:
    chunks = chunk_document("# Terms\n" + "y" * 4_000, max_chars=1_500)

    assert len(chunks) == 3
    assert all(len(chunk.content) <= 1_500 for chunk in chunks)
    assert "".join(c.content for c in chunks).count("y") > 4_000  # windows overlap


def test_hash_inside_code_block_is_not_a_heading() -> None:
    document = "# Setup\n```bash\n# install it\npip install bakery\n```"

    assert chunk_document(document) == [Chunk("Setup", "```bash\n# install it\npip install bakery\n```")]
