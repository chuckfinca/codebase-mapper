"""Swift language parser using regex patterns."""

import re
from typing import List
from .base_parser import BaseParser


class SwiftParser(BaseParser):
    """Parser for Swift source files."""

    # Regex pattern for import detection
    IMPORT_PATTERN = re.compile(r'^\s*import\s+(\w+)', re.MULTILINE)

    # Pattern for function definitions
    FUNCTION_PATTERN = re.compile(r'^\s*func\s+(\w+)\s*[(<]', re.MULTILINE)

    # Pattern for class definitions
    CLASS_PATTERN = re.compile(r'^\s*class\s+(\w+)\s*[:{]', re.MULTILINE)

    @staticmethod
    def extract_imports(file_content: str) -> List[str]:
        """Extract all import statements from Swift file."""
        imports = SwiftParser.IMPORT_PATTERN.findall(file_content)

        # Remove duplicates while preserving order
        seen = set()
        unique_imports = []
        for imp in imports:
            if imp not in seen:
                seen.add(imp)
                unique_imports.append(imp)

        return unique_imports

    @staticmethod
    def find_function_definitions(file_content: str) -> List[str]:
        """Find all function definitions in Swift file."""
        return SwiftParser.FUNCTION_PATTERN.findall(file_content)

    @staticmethod
    def find_class_definitions(file_content: str) -> List[str]:
        """Find all class definitions in Swift file."""
        return SwiftParser.CLASS_PATTERN.findall(file_content)

    @staticmethod
    def find_symbol_usage(file_content: str, symbol_name: str) -> bool:
        """Check if a symbol is used in Swift file."""
        # Escape special regex characters in symbol name
        escaped_symbol = re.escape(symbol_name)

        usage_patterns = [
            rf'\b{escaped_symbol}\s*\(',                  # function_call(
            rf'import\s+.*\b{escaped_symbol}\b',          # import symbol
            rf'\b{escaped_symbol}\b',                     # any reference
        ]

        for pattern_str in usage_patterns:
            if re.search(pattern_str, file_content):
                return True

        return False
