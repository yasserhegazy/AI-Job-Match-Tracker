"""Tests for the rules-based resume parser."""

from shared.parsing.resume_parser import (
    _classify_title_company,
    _normalize_date,
    _parse_experiences,
    _parse_skills,
    _parse_summary,
    _split_entries,
    _split_into_sections,
    parse_resume_text,
)

SAMPLE_RESUME_TEXT = """John Doe
john.doe@example.com
(555) 123-4567
San Francisco, CA

Experienced software engineer with 7+ years building scalable web applications and distributed systems. Passionate about clean code and developer experience.

Skills
Python, Django, FastAPI, JavaScript, TypeScript, React, Node.js, PostgreSQL, Redis, Docker, Kubernetes, AWS, CI/CD, Git

Experience

Senior Software Engineer
Acme Corp
January 2021 - Present
- Led migration of monolithic application to microservices architecture
- Reduced API response times by 40% through query optimization
- Mentored junior developers and conducted code reviews

Software Engineer
TechStart Inc.
June 2018 - December 2020
- Built RESTful APIs serving 1M+ daily requests
- Implemented CI/CD pipeline using GitHub Actions
- Developed real-time notification system using WebSockets

Education

B.S. in Computer Science
University of California, Berkeley
August 2014 - May 2018

Projects

AI Resume Parser
A tool that uses NLP to extract structured data from resumes.
- Built with Python, spaCy, and FastAPI
- Processes 100+ resumes per minute
https://github.com/johndoe/resume-parser

Portfolio Website
Personal portfolio built with Next.js and Tailwind CSS.
- Responsive design with dark mode support
https://johndoe.dev
"""


class TestSplitIntoSections:
    def test_identifies_all_sections(self):
        sections = _split_into_sections(SAMPLE_RESUME_TEXT)
        assert "skills" in sections
        assert "experience" in sections
        assert "education" in sections
        assert "projects" in sections

    def test_summary_from_preamble(self):
        sections = _split_into_sections(SAMPLE_RESUME_TEXT)
        assert "summary" in sections
        assert "scalable web applications" in sections["summary"]

    def test_no_contact_info_in_summary(self):
        sections = _split_into_sections(SAMPLE_RESUME_TEXT)
        summary = sections.get("summary", "")
        assert "john.doe@example.com" not in summary
        assert "(555)" not in summary

    def test_explicit_summary_header(self):
        text = "Summary\nExperienced developer with 5+ years.\n\nSkills\nPython"
        sections = _split_into_sections(text)
        assert "summary" in sections
        assert "Experienced developer" in sections["summary"]


class TestParseSummary:
    def test_parses_single_paragraph(self):
        result = _parse_summary("Experienced developer with 5 years.")
        assert result == "Experienced developer with 5 years."

    def test_collapses_whitespace(self):
        result = _parse_summary("Experienced   developer\n  with   5 years.")
        assert "  " not in result

    def test_empty_text(self):
        assert _parse_summary("") == ""


class TestParseSkills:
    def test_comma_separated(self):
        skills = _parse_skills("Python, Django, React, Node.js")
        names = {s["name"] for s in skills}
        assert "Python" in names
        assert "Django" in names
        assert "React" in names

    def test_bullet_list(self):
        text = "- Python\n- Django\n- React"
        skills = _parse_skills(text)
        names = {s["name"] for s in skills}
        assert "Python" in names
        assert "Django" in names

    def test_categorized_skills(self):
        text = "Languages: Python, Java, Go\nFrameworks: Django, Spring"
        skills = _parse_skills(text)
        names = {s["name"] for s in skills}
        assert "Python" in names
        assert "Django" in names

    def test_filters_invalid_skills(self):
        text = "Python, 42, a, , , Valid Skill"
        skills = _parse_skills(text)
        names = {s["name"] for s in skills}
        assert "Python" in names
        assert "42" not in names
        assert "a" not in names

    def test_empty_text(self):
        assert _parse_skills("") == []


class TestNormalizeDate:
    def test_month_year(self):
        assert _normalize_date("January 2021") == "2021-01"
        assert _normalize_date("Dec 2020") == "2020-12"

    def test_year_only(self):
        assert _normalize_date("2021") == "2021"

    def test_mm_yyyy(self):
        assert _normalize_date("1/2021") == "2021-01"
        assert _normalize_date("12/2020") == "2020-12"

    def test_empty(self):
        assert _normalize_date("") == ""


class TestParseResumeText:
    def test_full_resume_parse(self):
        result = parse_resume_text(SAMPLE_RESUME_TEXT)

        # Summary
        assert result["summary"]
        assert "software engineer" in result["summary"].lower()

        # Skills
        assert len(result["skills"]) > 5
        skill_names = {s["name"] for s in result["skills"]}
        assert "Python" in skill_names
        assert "Django" in skill_names

        # Experiences
        assert len(result["experiences"]) >= 2
        titles = [e["title"] for e in result["experiences"]]
        assert any("Senior" in t for t in titles)

        # Education
        assert len(result["education"]) >= 1
        assert any(
            "Berkeley" in e.get("institution_name", "")
            for e in result["education"]
        )

        # Projects
        assert len(result["projects"]) >= 1
        project_names = [p["name"] for p in result["projects"]]
        assert any("Resume Parser" in n for n in project_names)

    def test_empty_text(self):
        result = parse_resume_text("")
        assert result["summary"] == ""
        assert result["skills"] == []
        assert result["experiences"] == []
        assert result["education"] == []
        assert result["projects"] == []

    def test_minimal_resume(self):
        text = "Skills\nPython, Django\n\nExperience\nDeveloper\nSome Company\n2020 - Present"
        result = parse_resume_text(text)
        assert len(result["skills"]) >= 2
        assert len(result["experiences"]) >= 1

    def test_current_job_detected(self):
        result = parse_resume_text(SAMPLE_RESUME_TEXT)
        current_jobs = [e for e in result["experiences"] if e.get("is_current")]
        assert len(current_jobs) >= 1

    def test_github_url_extracted(self):
        result = parse_resume_text(SAMPLE_RESUME_TEXT)
        urls = [p.get("repo_url", "") for p in result["projects"]]
        assert any("github.com" in u for u in urls)


# --- CV format: Company first, Title+Date second, ● bullets, no blank lines ---

COMPANY_FIRST_EXPERIENCE_TEXT = (
    "Approved Technologies W.L.L Palestine\n"
    "Software Engineer, Hybrid Sep 2025 - Feb 2026\n"
    "● Developed and maintained backend services using Django REST Framework\n"
    "● Optimized high-traffic backend APIs, reducing average response time by 35%\n"
    "● Wrote comprehensive unit and integration tests achieving 90% code coverage\n"
    "TechVision Solutions Ltd.\n"
    "Backend Software Engineer Intern, Hybrid Jun 2024 - Aug 2024\n"
    "● Built RESTful APIs serving 500K+ daily requests\n"
    "● Implemented caching layer with Redis reducing DB load by 40%"
)

COMPANY_FIRST_RESUME_TEXT = """Yasser Khalil
yasser@example.com
+970-599-123456

Experienced backend engineer with 2+ years building scalable APIs and distributed systems.

Skills
Python, Django, FastAPI, PostgreSQL, Redis, Docker, Git, REST APIs

Experience

Approved Technologies W.L.L Palestine
Software Engineer, Hybrid Sep 2025 - Feb 2026
● Developed and maintained backend services using Django REST Framework
● Optimized high-traffic backend APIs, reducing average response time by 35%
● Wrote comprehensive unit and integration tests achieving 90% code coverage

TechVision Solutions Ltd.
Backend Software Engineer Intern, Hybrid Jun 2024 - Aug 2024
● Built RESTful APIs serving 500K+ daily requests
● Implemented caching layer with Redis reducing DB load by 40%

Education

B.S. in Computer Science
An-Najah National University
September 2021 - June 2025
"""


class TestExperienceParsingFormats:
    """Tests for various CV experience section formats."""

    def test_company_first_format_entry_splitting(self):
        """Entries should be correctly split even without blank lines."""
        entries = _split_entries(COMPANY_FIRST_EXPERIENCE_TEXT)
        assert len(entries) == 2

    def test_company_first_format_fields(self):
        """Company, title, dates, description parsed correctly for company-first format."""
        experiences = _parse_experiences(COMPANY_FIRST_EXPERIENCE_TEXT)
        assert len(experiences) == 2

        exp1 = experiences[0]
        assert "Approved Technologies" in exp1["company_name"]
        assert "Software Engineer" in exp1["title"]
        assert exp1["start_date"] == "2025-09"
        assert exp1["end_date"] == "2026-02"
        assert "Django REST Framework" in exp1["description"]

        exp2 = experiences[1]
        assert "TechVision" in exp2["company_name"]
        assert "Intern" in exp2["title"]
        assert exp2["start_date"] == "2024-06"
        assert exp2["end_date"] == "2024-08"
        assert "RESTful APIs" in exp2["description"]

    def test_filled_circle_bullet_detected(self):
        """● (U+25CF) should be recognized as a bullet and stripped from descriptions."""
        experiences = _parse_experiences(COMPANY_FIRST_EXPERIENCE_TEXT)
        for exp in experiences:
            assert "●" not in exp["description"]
            assert exp["description"]  # description should not be empty

    def test_filled_circle_bullet_not_in_company_or_title(self):
        """Bullet lines should not bleed into company or title fields."""
        experiences = _parse_experiences(COMPANY_FIRST_EXPERIENCE_TEXT)
        for exp in experiences:
            assert "●" not in exp.get("company_name", "")
            assert "●" not in exp.get("title", "")
            assert "Optimized" not in exp.get("company_name", "")
            assert "Built" not in exp.get("company_name", "")

    def test_title_first_format_still_works(self):
        """Original title-first format (from SAMPLE_RESUME_TEXT) should still parse correctly."""
        result = parse_resume_text(SAMPLE_RESUME_TEXT)
        experiences = result["experiences"]
        assert len(experiences) >= 2

        senior = next(e for e in experiences if "Senior" in e["title"])
        assert "Acme Corp" in senior["company_name"]
        assert senior["is_current"] is True
        assert senior["start_date"] == "2021-01"

        swe = next(e for e in experiences if "TechStart" in e["company_name"])
        assert "Software Engineer" in swe["title"]
        assert swe["start_date"] == "2018-06"
        assert swe["end_date"] == "2020-12"

    def test_classify_title_company_with_title_keywords(self):
        """Line with engineer/intern/etc. should be classified as title."""
        title, company = _classify_title_company(
            "Approved Technologies W.L.L",
            "Software Engineer, Hybrid",
        )
        assert title == "Software Engineer, Hybrid"
        assert company == "Approved Technologies W.L.L"

    def test_classify_title_company_title_first(self):
        """When title is first and company second, both should be identified."""
        title, company = _classify_title_company(
            "Senior Software Engineer",
            "Acme Corp",
        )
        assert title == "Senior Software Engineer"
        assert company == "Acme Corp"

    def test_classify_title_company_ambiguous_falls_back(self):
        """When neither line has clear keywords, default to line1=title."""
        title, company = _classify_title_company("Alpha Team", "Beta Group")
        # "Group" is a company keyword, so Beta Group should be company
        assert company == "Beta Group"
        assert title == "Alpha Team"

    def test_full_company_first_resume_parse(self):
        """Full end-to-end parse of a company-first format resume."""
        result = parse_resume_text(COMPANY_FIRST_RESUME_TEXT)

        assert result["summary"]
        assert "backend" in result["summary"].lower()

        assert len(result["skills"]) >= 5
        skill_names = {s["name"] for s in result["skills"]}
        assert "Python" in skill_names
        assert "Django" in skill_names

        assert len(result["experiences"]) == 2
        exp1 = result["experiences"][0]
        assert "Approved Technologies" in exp1["company_name"]
        assert "Software Engineer" in exp1["title"]

        assert len(result["education"]) >= 1

    def test_blank_line_separated_entries_no_regression(self):
        """Entries separated by blank lines should still split correctly."""
        text = (
            "Senior Developer\n"
            "Acme Corp\n"
            "Jan 2020 - Present\n"
            "- Led the team\n"
            "\n"
            "Junior Developer\n"
            "Beta Inc.\n"
            "Jan 2018 - Dec 2019\n"
            "- Wrote code"
        )
        entries = _split_entries(text)
        assert len(entries) == 2
