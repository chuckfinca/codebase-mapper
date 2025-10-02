"""JavaScript/TypeScript language parser using regex patterns."""

import re
from typing import List
from .base_parser import BaseParser


class JSParser(BaseParser):
    """Parser for JavaScript and TypeScript source files."""

    # Regex patterns for import detection
    IMPORT_PATTERNS = [
        re.compile(r'import\s+.*\s+from\s+[\'"](.+?)[\'"]', re.MULTILINE),  # import x from 'module'
        re.compile(r'require\([\'"](.+?)[\'"]\)', re.MULTILINE),             # require('module')
        re.compile(r'import\s*\([\'"](.+?)[\'"]\)', re.MULTILINE),           # dynamic import()
    ]

    # Pattern for function definitions (regular and arrow functions)
    FUNCTION_PATTERNS = [
        re.compile(r'function\s+(\w+)\s*\(', re.MULTILINE),                  # function name()
        re.compile(r'const\s+(\w+)\s*=\s*(?:async\s+)?\(', re.MULTILINE),   # const name = (
        re.compile(r'let\s+(\w+)\s*=\s*(?:async\s+)?\(', re.MULTILINE),     # let name = (
        re.compile(r'var\s+(\w+)\s*=\s*(?:async\s+)?\(', re.MULTILINE),     # var name = (
        re.compile(r'export\s+function\s+(\w+)\s*\(', re.MULTILINE),         # export function name()
        re.compile(r'export\s+const\s+(\w+)\s*=\s*(?:async\s+)?\(', re.MULTILINE),  # export const name = (
    ]

    # Pattern for class definitions
    CLASS_PATTERN = re.compile(r'class\s+(\w+)\s*[{extends]', re.MULTILINE)

    @staticmethod
    def extract_imports(file_content: str) -> List[str]:
        """Extract all import statements from JavaScript/TypeScript file."""
        imports = []

        for pattern in JSParser.IMPORT_PATTERNS:
            matches = pattern.findall(file_content)
            imports.extend(matches)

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
        """Find all function definitions in JavaScript/TypeScript file."""
        functions = []

        for pattern in JSParser.FUNCTION_PATTERNS:
            matches = pattern.findall(file_content)
            functions.extend(matches)

        # Remove duplicates while preserving order
        seen = set()
        unique_functions = []
        for func in functions:
            if func not in seen:
                seen.add(func)
                unique_functions.append(func)

        return unique_functions

    @staticmethod
    def find_class_definitions(file_content: str) -> List[str]:
        """Find all class definitions in JavaScript/TypeScript file."""
        return JSParser.CLASS_PATTERN.findall(file_content)

    @staticmethod
    def find_symbol_usage(file_content: str, symbol_name: str) -> bool:
        """Check if a symbol is used in JavaScript/TypeScript file."""
        # Escape special regex characters in symbol name
        escaped_symbol = re.escape(symbol_name)

        usage_patterns = [
            rf'\b{escaped_symbol}\s*\(',                          # function_call(
            rf'import\s+.*\b{escaped_symbol}\b.*\s+from',         # import {symbol} from
            rf'import\s+{escaped_symbol}\s+from',                 # import symbol from
            rf'require\([\'"].*{escaped_symbol}.*[\'"]\)',        # require with symbol name
            rf'\b{escaped_symbol}\b',                             # any reference
        ]

        for pattern_str in usage_patterns:
            if re.search(pattern_str, file_content):
                return True

        return False
