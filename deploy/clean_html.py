from pathlib import Path
import re

# Resolve docs directory relative to this script
WEBSITE_DIR = Path(__file__).resolve().parent.parent / "docs"

# Match individual HTML section elements
SECTION_PATTERN = re.compile(
    r"<section\b[^>]*>.*?</section\s*>",
    re.IGNORECASE | re.DOTALL
)

# Identify the opening tag's CSS classes
CLASS_PATTERN = re.compile(
    r'\bclass\s*=\s*(["\'])(.*?)\1',
    re.IGNORECASE | re.DOTALL
)

# Mobirise promotional link
MOBIRISE_LINK = re.compile(
    r'https?://(?:www\.)?mobiri\.se(?:/|["\'])',
    re.IGNORECASE
)

# Other Mobirise advertising links
MOBIRISE_AD = re.compile(
    r'https?://(?:www\.)?mobirise\.com(?:/|["\'])',
    re.IGNORECASE
)

# Characteristic transparent image
TRACKING_IMAGE = re.compile(
    r'data:image/gif;base64,',
    re.IGNORECASE
)


def is_mobirise_branding(section):
    """
    Identify the Mobirise-generated promotional footer.

    Requires:
      1. A section with class display-7
      2. A mobiri.se promotional link
      3. Either the embedded GIF or a mobirise.com link

    This avoids removing legitimate website sections.
    """

    opening_tag = section.split(">", 1)[0]

    class_match = CLASS_PATTERN.search(opening_tag)

    if not class_match:
        return False

    classes = class_match.group(2).split()

    if "display-7" not in classes:
        return False

    if not MOBIRISE_LINK.search(section):
        return False

    if not (
        TRACKING_IMAGE.search(section)
        or MOBIRISE_AD.search(section)
    ):
        return False

    return True


def remove_mobirise_branding(html):
    removed = 0

    def replace_section(match):
        nonlocal removed

        section = match.group(0)

        if is_mobirise_branding(section):
            removed += 1
            return ""

        return section

    cleaned = SECTION_PATTERN.sub(
        replace_section,
        html
    )

    return cleaned, removed


def main():
    if not WEBSITE_DIR.is_dir():
        raise FileNotFoundError(
            f"Website directory not found: {WEBSITE_DIR}"
        )

    html_files = sorted(WEBSITE_DIR.rglob("*.html"))

    total_removed = 0
    modified_files = 0

    for file in html_files:
        html = file.read_text(encoding="utf-8-sig")

        cleaned, count = remove_mobirise_branding(html)

        relative_path = file.relative_to(WEBSITE_DIR)

        if count == 0:
            print(f"UNCHANGED: {relative_path}")
            continue

        file.write_text(cleaned, encoding="utf-8")

        modified_files += 1
        total_removed += count

        print(
            f"UPDATED: {relative_path} "
            f"({count} branding sections removed)"
        )

    print()
    print("=" * 50)
    print("Mobirise Branding Cleanup Complete")
    print("=" * 50)
    print(f"HTML files scanned: {len(html_files)}")
    print(f"HTML files modified: {modified_files}")
    print(f"Branding sections removed: {total_removed}")


if __name__ == "__main__":
    main()
