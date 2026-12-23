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


def fix_mobile_header():
    css_file = (
        Path(__file__).resolve().parent.parent
        / "docs"
        / "assets"
        / "mobirise"
        / "css"
        / "mbr-additional.css"
    )

    if not css_file.is_file():
        raise FileNotFoundError(css_file)

    start_marker = "/* EWB-PHILLY HEADER FIX START */"
    end_marker = "/* EWB-PHILLY HEADER FIX END */"

    header_css = """/* EWB-PHILLY HEADER FIX START */

@media (max-width: 992px) {

  /* Make the floating header nearly full width */
  .cid-tJS6tZXiPa .navbar .container {
	width: 96% !important;
	max-width: 96% !important;
	margin-left: auto !important;
	margin-right: auto !important;
	padding-left: 12px !important;
	padding-right: 12px !important;
  }

  /* Increase header height */
  .cid-tJS6tZXiPa .navbar {
	min-height: 85px !important;
  }

  /* Give the logo most of the available space */
  .cid-tJS6tZXiPa .navbar .navbar-brand {
	flex: 1 1 calc(100% - 55px) !important;
	width: calc(100% - 55px) !important;
	max-width: calc(100% - 55px) !important;
	min-width: 0 !important;
	padding-right: 0 !important;
  }

  /* Expand logo container */
  .cid-tJS6tZXiPa .navbar .navbar-logo,
  .cid-tJS6tZXiPa .navbar .navbar-logo a {
	display: block !important;
	width: 100% !important;
	max-width: 100% !important;
  }

  /* Enlarge logo without distortion */
  .cid-tJS6tZXiPa .navbar .navbar-logo img,
  .cid-tJS6tZXiPa .navbar.navbar-short .navbar-logo img {
	display: block !important;
	width: 100% !important;
	max-width: 100% !important;
	height: auto !important;
	max-height: 85px !important;
	object-fit: contain !important;
	object-position: left center !important;
  }

  /* Keep hamburger aligned on the right */
  .cid-tJS6tZXiPa .navbar .navbar-toggler {
	flex-shrink: 0 !important;
	margin-left: auto !important;
  }
  
  /* Make the white rounded rectangle taller */
  .cid-tJS6tZXiPa .navbar .container {
	min-height: 105px !important;
	height: auto !important;
	padding-top: 5px !important;
	padding-bottom: 5px !important;
	box-sizing: border-box !important;
	align-items: center !important;
  }
}

/* EWB-PHILLY HEADER FIX END */"""

    css = css_file.read_text(encoding="utf-8")

    # Remove the previous custom override, if present.
    if start_marker in css:
        start = css.index(start_marker)

        if end_marker not in css[start:]:
            raise ValueError(
                "Header CSS contains a start marker "
                "without an end marker."
            )

        end = css.index(end_marker, start) + len(end_marker)

        css = css[:start] + css[end:]

    # Append the override after all Mobirise-generated CSS.
    css = css.rstrip() + "\n\n" + header_css.strip() + "\n"

    css_file.write_text(css, encoding="utf-8")

    print("UPDATED: Mobile header CSS")


def fix_local_asset_paths():
    """
    Convert machine-specific local asset URLs into relative URLs.

    Examples:
        file:///C:/Users/name/project/assets/images/video.mp4
            -> assets/images/video.mp4

        file:///home/name/project/assets/images/photo.jpg
            -> assets/images/photo.jpg

        file:///Users/name/project/assets/images/photo.jpg
            -> assets/images/photo.jpg

        C:\\Users\\name\\project\\assets\\images\\photo.jpg
            -> assets/images/photo.jpg

    Only paths containing /assets/ are modified.
    """

    website_dir = Path(__file__).resolve().parent.parent / "docs"

    if not website_dir.is_dir():
        raise FileNotFoundError(website_dir)

    # Match file:// URLs or absolute filesystem paths
    # that contain the website's assets directory.
    local_asset_pattern = re.compile(
        r"""
        (?:
            file:(?:/{2,3})
            |
            [A-Za-z]:[/\\]
            |
            /(?:Users|home|mnt)/
        )
        [^"'<>]*?
        [/\\]assets[/\\]
        (?P<asset_path>[^"'<>\\s]+)
        """,
        re.IGNORECASE | re.VERBOSE
    )

    total_replacements = 0
    modified_files = 0

    for html_file in sorted(website_dir.rglob("*.html")):

        html = html_file.read_text(encoding="utf-8-sig")

        def replace_path(match):
            nonlocal total_replacements

            asset_path = match.group("asset_path")

            # Normalize Windows separators
            asset_path = asset_path.replace("\\", "/")

            total_replacements += 1

            return f"assets/{asset_path}"

        cleaned = local_asset_pattern.sub(replace_path, html)

        if cleaned != html:
            html_file.write_text(cleaned, encoding="utf-8")
            modified_files += 1

            print(
                f"UPDATED: {html_file.relative_to(website_dir)}"
            )

    print()
    print("Local Asset Path Cleanup")
    print(f"HTML files modified: {modified_files}")
    print(f"Paths corrected: {total_replacements}")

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

    print("Fixing CSS for header")
    fix_mobile_header()

    print("Fixing absolute paths in html files")
    fix_local_asset_paths()

if __name__ == "__main__":
    main()
