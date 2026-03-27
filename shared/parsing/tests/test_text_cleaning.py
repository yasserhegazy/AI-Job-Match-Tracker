"""Tests for the text_cleaning module."""

from shared.parsing.text_cleaning import clean_extracted_text


class TestCleanExtractedText:
    def test_empty_string(self):
        assert clean_extracted_text("") == ""

    def test_none_like(self):
        assert clean_extracted_text("") == ""

    def test_smart_quotes_replaced(self):
        text = "\u201cHello\u201d and \u2018world\u2019"
        result = clean_extracted_text(text)
        assert '"Hello"' in result
        assert "'world'" in result

    def test_em_dash_replaced(self):
        text = "Python \u2014 Expert"
        result = clean_extracted_text(text)
        assert "Python -- Expert" in result

    def test_en_dash_replaced(self):
        text = "2020\u20132023"
        result = clean_extracted_text(text)
        assert "2020-2023" in result

    def test_excessive_blank_lines_collapsed(self):
        text = "Line 1\n\n\n\n\nLine 2"
        result = clean_extracted_text(text)
        assert result == "Line 1\n\nLine 2"

    def test_trailing_whitespace_stripped(self):
        text = "Hello   \nWorld   "
        result = clean_extracted_text(text)
        assert result == "Hello\nWorld"

    def test_non_breaking_space_replaced(self):
        text = "Hello\u00a0World"
        result = clean_extracted_text(text)
        assert "Hello World" in result

    def test_zero_width_chars_removed(self):
        text = "Hello\u200bWorld\ufeff"
        result = clean_extracted_text(text)
        assert result == "HelloWorld"

    def test_preserves_normal_text(self):
        text = "Software Engineer with 5 years of experience.\nSkills: Python, Django"
        result = clean_extracted_text(text)
        assert "Software Engineer" in result
        assert "Python, Django" in result
