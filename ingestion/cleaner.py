import re

class TextCleaner:
    """Handles cleaning of extracted PDF text to remove noise, extra spaces, and blank lines."""


    @staticmethod
    def clean_text(text:str)->str:
        """Cleans a single text string by fixing whitespace and redundant newlines."""

        if not text:
            return ""

        # 1. Replace multiple spaces/tabs with a single space

        text = re.sub(r'[ \t]+',' ',text)

        # 2. Normalize multiple consecutive blank lines down to a maximum of two
        text = re.sub(r'\n[ \t]*\n(?:[ \t]*\n)+', '\n\n', text)
        
        # 3. Strip trailing/leading whitespaces from each line
        lines = [line.strip() for line in text.splitlines()]

        # Rejoin lines (filtering out completely empty lines if you prefer a compact block)
        cleaned_text = '\n'.join(lines)

        return cleaned_text.strip()

            