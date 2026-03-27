"""Rules-based V1 resume parser.

Extracts structured data from cleaned resume text using section header
detection and regex-based pattern matching. Designed to handle standard
resume formats with common section headers.
"""

import re
from typing import Any

# Section header patterns (case-insensitive, line-anchored)
SECTION_PATTERNS = {
    "summary": re.compile(
        r"^(?:summary|professional\s+summary|profile|about(?:\s+me)?|"
        r"objective|career\s+(?:summary|objective|profile))\s*:?\s*$",
        re.IGNORECASE,
    ),
    "skills": re.compile(
        r"^(?:skills|technical\s+skills|core\s+(?:skills|competencies)|"
        r"competencies|technologies|tech\s+stack|expertise)\s*:?\s*$",
        re.IGNORECASE,
    ),
    "experience": re.compile(
        r"^(?:experience|work\s+experience|professional\s+experience|"
        r"employment(?:\s+history)?|work\s+history)\s*:?\s*$",
        re.IGNORECASE,
    ),
    "education": re.compile(
        r"^(?:education|academic\s+(?:background|qualifications)|"
        r"qualifications|degrees?)\s*:?\s*$",
        re.IGNORECASE,
    ),
    "projects": re.compile(
        r"^(?:projects|personal\s+projects|key\s+projects|"
        r"selected\s+projects|portfolio)\s*:?\s*$",
        re.IGNORECASE,
    ),
}

# Date patterns
DATE_PATTERN = re.compile(
    r"(?:(?:Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|Jun(?:e)?|"
    r"Jul(?:y)?|Aug(?:ust)?|Sep(?:tember)?|Oct(?:ober)?|Nov(?:ember)?|"
    r"Dec(?:ember)?)\s*[,.]?\s*\d{4}|\d{1,2}/\d{4}|\d{4})",
    re.IGNORECASE,
)

DATE_RANGE_PATTERN = re.compile(
    r"(" + DATE_PATTERN.pattern + r")"
    r"\s*(?:[-–—]|to)\s*"
    r"(" + DATE_PATTERN.pattern + r"|[Pp]resent|[Cc]urrent|[Nn]ow)",
    re.IGNORECASE,
)

# URL pattern
URL_PATTERN = re.compile(
    r"https?://[^\s,;)\"'>]+",
    re.IGNORECASE,
)


def parse_resume_text(text: str) -> dict[str, Any]:
    """Parse cleaned resume text into structured sections.

    Returns a dict with keys: summary, skills, experiences, education, projects.
    """
    sections = _split_into_sections(text)

    return {
        "summary": _parse_summary(sections.get("summary", "")),
        "skills": _parse_skills(sections.get("skills", "")),
        "experiences": _parse_experiences(sections.get("experience", "")),
        "education": _parse_education(sections.get("education", "")),
        "projects": _parse_projects(sections.get("projects", "")),
    }


def _split_into_sections(text: str) -> dict[str, str]:
    """Split text into labeled sections based on header detection."""
    lines = text.split("\n")
    sections: dict[str, str] = {}
    current_section: str | None = None
    current_lines: list[str] = []
    preamble_lines: list[str] = []

    for line in lines:
        stripped = line.strip()
        matched_section = _match_section_header(stripped)

        if matched_section:
            # Save the previous section
            if current_section:
                sections[current_section] = "\n".join(current_lines).strip()
            elif current_lines:
                preamble_lines = current_lines[:]

            current_section = matched_section
            current_lines = []
        else:
            current_lines.append(line)

    # Save the last section
    if current_section:
        sections[current_section] = "\n".join(current_lines).strip()

    # If no summary section was found, use the preamble (text before first header)
    if "summary" not in sections and preamble_lines:
        preamble_text = "\n".join(preamble_lines).strip()
        # Filter out lines that look like contact info (name, email, phone, links)
        summary_lines = [
            line for line in preamble_text.split("\n")
            if not _is_contact_line(line)
        ]
        preamble_summary = "\n".join(summary_lines).strip()
        if preamble_summary and len(preamble_summary) > 20:
            sections["summary"] = preamble_summary

    return sections


def _match_section_header(line: str) -> str | None:
    """Check if a line matches any known section header."""
    if not line or len(line) > 60:
        return None

    for section_name, pattern in SECTION_PATTERNS.items():
        if pattern.match(line):
            return section_name

    return None


def _is_contact_line(line: str) -> bool:
    """Check if a line looks like contact information."""
    line = line.strip()
    if not line:
        return True

    # Email
    if re.search(r"[\w.+-]+@[\w-]+\.[\w.-]+", line):
        return True
    # Phone
    if re.search(r"[\+]?[\d\s\-().]{7,15}", line) and len(line) < 30:
        return True
    # LinkedIn / GitHub URL on its own line
    if re.search(r"(?:linkedin|github)\.com", line, re.IGNORECASE) and len(line) < 80:
        return True
    # Location-like pattern (City, State or City, Country)
    if re.match(r"^[A-Z][a-z]+(?:\s[A-Z][a-z]+)?,\s*[A-Z]{2}(?:\s\d{5})?$", line):
        return True

    return False


def _parse_summary(text: str) -> str:
    """Extract summary/objective text."""
    if not text:
        return ""
    # Take the first substantial paragraph
    paragraphs = [p.strip() for p in text.split("\n\n") if p.strip()]
    if paragraphs:
        return " ".join(paragraphs[0].split())
    return " ".join(text.split())


def _parse_skills(text: str) -> list[dict[str, str]]:
    """Extract skills from a skills section.

    Handles comma-separated, pipe-separated, and bullet-point lists.
    """
    if not text:
        return []

    skills = set()

    for line in text.split("\n"):
        line = line.strip()
        if not line:
            continue

        # Remove common prefixes like "- ", "• ", "* ", "● "
        line = re.sub(r"^[-•*▪▸›●○■]\s*", "", line)

        # Handle "Category: skill1, skill2" format
        if ":" in line:
            _, _, after_colon = line.partition(":")
            line = after_colon.strip()

        # Split by common delimiters
        raw_skills = re.split(r"[,|;•·/]|\s{2,}", line)

        for skill in raw_skills:
            skill = skill.strip().strip("-•*●○■").strip()
            # Validate: reasonable skill name (2-50 chars, not just numbers/symbols)
            if skill and 2 <= len(skill) <= 50 and re.search(r"[a-zA-Z]", skill):
                skills.add(skill)

    return [{"name": s} for s in sorted(skills)]


def _parse_experiences(text: str) -> list[dict[str, Any]]:
    """Extract work experience entries."""
    if not text:
        return []

    entries = _split_entries(text)
    experiences = []

    for entry in entries:
        experience = _parse_single_experience(entry)
        if experience and (experience.get("company_name") or experience.get("title")):
            experiences.append(experience)

    return experiences


def _parse_single_experience(text: str) -> dict[str, Any]:
    """Parse a single experience entry."""
    lines = [ln.strip() for ln in text.strip().split("\n") if ln.strip()]
    if not lines:
        return {}

    result: dict[str, Any] = {
        "company_name": "",
        "title": "",
        "start_date": "",
        "end_date": "",
        "is_current": False,
        "description": "",
    }

    # Try to find date range
    date_match = DATE_RANGE_PATTERN.search(text)
    if date_match:
        result["start_date"] = _normalize_date(date_match.group(1))
        end_raw = date_match.group(2) if date_match.lastindex and date_match.lastindex >= 2 else ""
        if end_raw and end_raw.lower() in ("present", "current", "now"):
            result["is_current"] = True
            result["end_date"] = ""
        else:
            result["end_date"] = _normalize_date(end_raw)

    # First line is typically title or company
    # Second line is typically the other (company or title)
    header_lines = []
    description_lines = []

    for line in lines:
        # Skip lines that are just dates
        line_without_dates = DATE_RANGE_PATTERN.sub("", line).strip()
        line_without_dates = DATE_PATTERN.sub("", line_without_dates).strip()
        line_without_dates = re.sub(r"^[-–—|,]\s*", "", line_without_dates).strip()

        if not line_without_dates:
            continue

        if len(header_lines) < 2 and not line.startswith(("-", "•", "*", "▪", "●", "○", "■")):
            header_lines.append(line_without_dates)
        else:
            clean = re.sub(r"^[-•*▪▸›●○■]\s*", "", line).strip()
            if clean:
                description_lines.append(clean)

    # Assign company and title from header lines using heuristic
    if len(header_lines) >= 2:
        title, company = _classify_title_company(header_lines[0], header_lines[1])
        result["title"] = title
        result["company_name"] = company
    elif len(header_lines) == 1:
        result["title"] = header_lines[0]

    result["description"] = "\n".join(description_lines)

    return result


# Keywords that indicate a job title
_TITLE_KEYWORDS = re.compile(
    r"\b(?:engineer|developer|programmer|architect|designer|analyst|scientist|"
    r"manager|director|lead|senior|junior|mid[- ]?level|intern|consultant|"
    r"administrator|coordinator|specialist|officer|president|vice\s+president|"
    r"head\s+of|chief|cto|ceo|cfo|coo|vp|devops|sre|qa|full[- ]?stack|"
    r"front[- ]?end|back[- ]?end|software|data|cloud|mobile|web|ui|ux|"
    r"product|project|program|technical|principal|staff|associate|trainee|"
    r"assistant|fellow|hybrid|remote|on[- ]?site|part[- ]?time|full[- ]?time|"
    r"freelance|contract)\b",
    re.IGNORECASE,
)

# Keywords that indicate a company name
_COMPANY_KEYWORDS = re.compile(
    r"\b(?:inc\.?|corp\.?|corporation|llc|ltd\.?|limited|l\.?l\.?c\.?|"
    r"w\.?l\.?l\.?|gmbh|s\.?a\.?|plc|co\.?|company|group|partners|"
    r"technologies|solutions|systems|services|consulting|labs?|"
    r"studios?|digital|media|agency|enterprises?|foundation|"
    r"institute|university|college|hospital|bank|pharma)\b",
    re.IGNORECASE,
)


def _classify_title_company(line1: str, line2: str) -> tuple[str, str]:
    """Determine which header line is the job title and which is the company.

    Uses keyword scoring. Returns (title, company_name).
    Falls back to (line1=title, line2=company) if ambiguous, preserving
    backward compatibility with the original parser behavior.
    """
    score1_title = len(_TITLE_KEYWORDS.findall(line1))
    score1_company = len(_COMPANY_KEYWORDS.findall(line1))
    score2_title = len(_TITLE_KEYWORDS.findall(line2))
    score2_company = len(_COMPANY_KEYWORDS.findall(line2))

    # Net "title-ness" score for each line: positive = more title-like
    net1 = score1_title - score1_company
    net2 = score2_title - score2_company

    if net1 > net2:
        return line1, line2
    elif net2 > net1:
        return line2, line1

    # Tie-break: default to line1=title, line2=company (original behavior)
    return line1, line2


def _parse_education(text: str) -> list[dict[str, Any]]:
    """Extract education entries."""
    if not text:
        return []

    entries = _split_entries(text)
    education = []

    for entry in entries:
        edu = _parse_single_education(entry)
        if edu and (edu.get("institution_name") or edu.get("degree_name")):
            education.append(edu)

    return education


def _parse_single_education(text: str) -> dict[str, Any]:
    """Parse a single education entry."""
    lines = [ln.strip() for ln in text.strip().split("\n") if ln.strip()]
    if not lines:
        return {}

    result: dict[str, Any] = {
        "institution_name": "",
        "degree_name": "",
        "field_of_study": "",
        "start_date": "",
        "end_date": "",
    }

    # Find date range
    date_match = DATE_RANGE_PATTERN.search(text)
    if date_match:
        result["start_date"] = _normalize_date(date_match.group(1))
        end_raw = date_match.group(2) if date_match.lastindex and date_match.lastindex >= 2 else ""
        result["end_date"] = _normalize_date(end_raw)

    # Look for degree patterns (Bachelor, Master, B.S., M.S., Ph.D., etc.)
    degree_pattern = re.compile(
        r"(?:Bachelor|Master|Doctor|Associate|B\.?S\.?|M\.?S\.?|B\.?A\.?|M\.?A\.?|"
        r"Ph\.?D\.?|M\.?B\.?A\.?|B\.?Sc\.?|M\.?Sc\.?|B\.?Eng\.?|M\.?Eng\.?)"
        r"[^,\n]*",
        re.IGNORECASE,
    )

    header_lines = []
    for line in lines:
        line_clean = DATE_RANGE_PATTERN.sub("", line).strip()
        line_clean = DATE_PATTERN.sub("", line_clean).strip()
        line_clean = re.sub(r"^[-–—|,]\s*", "", line_clean).strip()
        if line_clean:
            header_lines.append(line_clean)

    # Try to identify degree vs institution
    for line in header_lines[:3]:
        degree_match = degree_pattern.search(line)
        if degree_match and not result["degree_name"]:
            result["degree_name"] = line.strip()
            # Try to split "B.S. in Computer Science"
            field_match = re.search(r"(?:in|of)\s+(.+)", line, re.IGNORECASE)
            if field_match:
                result["field_of_study"] = field_match.group(1).strip()
        elif not result["institution_name"]:
            result["institution_name"] = line.strip()

    # If we only got one line and no degree was detected, it might be the institution
    if not result["institution_name"] and header_lines:
        result["institution_name"] = header_lines[0]

    return result


def _parse_projects(text: str) -> list[dict[str, Any]]:
    """Extract project entries."""
    if not text:
        return []

    entries = _split_entries(text)
    projects = []

    for entry in entries:
        project = _parse_single_project(entry)
        if project and project.get("name"):
            projects.append(project)

    return projects


def _parse_single_project(text: str) -> dict[str, Any]:
    """Parse a single project entry."""
    lines = [ln.strip() for ln in text.strip().split("\n") if ln.strip()]
    if not lines:
        return {}

    result: dict[str, Any] = {
        "name": "",
        "description": "",
        "repo_url": "",
    }

    # Extract URLs
    urls = URL_PATTERN.findall(text)
    for url in urls:
        if "github" in url.lower():
            result["repo_url"] = url
            break
    if not result["repo_url"] and urls:
        result["repo_url"] = urls[0]

    # First non-bullet line is the project name
    description_lines = []
    for i, line in enumerate(lines):
        line_clean = URL_PATTERN.sub("", line).strip()
        line_clean = re.sub(r"^[-–—|,]\s*", "", line_clean).strip()

        if i == 0 and line_clean:
            result["name"] = line_clean
        elif line_clean:
            clean = re.sub(r"^[-•*▪▸›●○■]\s*", "", line_clean).strip()
            if clean:
                description_lines.append(clean)

    result["description"] = "\n".join(description_lines)

    return result


def _split_entries(text: str) -> list[str]:
    """Split a section into individual entries.

    Uses blank lines and date ranges on new lines as entry boundaries.
    """
    if not text:
        return []

    # First try splitting by double newlines
    blocks = re.split(r"\n\s*\n", text)
    if len(blocks) > 1:
        return [b.strip() for b in blocks if b.strip()]

    # If no blank line separation, try splitting where a new date range starts
    lines = text.split("\n")
    entries: list[str] = []
    current: list[str] = []
    bullet_chars = ("-", "•", "*", "●", "○", "■")

    for line in lines:
        # A new entry might start with a date range or a title-like line
        if current and DATE_RANGE_PATTERN.search(line) and not line.strip().startswith(bullet_chars):
            # Check if the previous line looks like a company/header line
            # that belongs with this new entry (no date, not a bullet)
            prev = current[-1].strip() if current else ""
            if (
                prev
                and not DATE_RANGE_PATTERN.search(prev)
                and not DATE_PATTERN.search(prev)
                and not prev.startswith(bullet_chars)
            ):
                # Move the preceding header line to the new entry
                header_line = current.pop()
                entries.append("\n".join(current))
                current = [header_line]
            else:
                entries.append("\n".join(current))
                current = []
        current.append(line)

    if current:
        entries.append("\n".join(current))

    return [e.strip() for e in entries if e.strip()]


def _normalize_date(date_str: str) -> str:
    """Normalize date string to YYYY-MM format."""
    if not date_str:
        return ""

    date_str = date_str.strip()

    # Already in YYYY format
    if re.match(r"^\d{4}$", date_str):
        return date_str

    # MM/YYYY format
    mm_yyyy = re.match(r"^(\d{1,2})/(\d{4})$", date_str)
    if mm_yyyy:
        return f"{mm_yyyy.group(2)}-{mm_yyyy.group(1).zfill(2)}"

    # Month YYYY format
    month_names = {
        "jan": "01", "feb": "02", "mar": "03", "apr": "04",
        "may": "05", "jun": "06", "jul": "07", "aug": "08",
        "sep": "09", "oct": "10", "nov": "11", "dec": "12",
    }

    month_match = re.match(
        r"^(jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|jun(?:e)?|"
        r"jul(?:y)?|aug(?:ust)?|sep(?:tember)?|oct(?:ober)?|nov(?:ember)?|"
        r"dec(?:ember)?)[,.]?\s*(\d{4})$",
        date_str,
        re.IGNORECASE,
    )
    if month_match:
        month_key = month_match.group(1)[:3].lower()
        year = month_match.group(2)
        return f"{year}-{month_names[month_key]}"

    return date_str
