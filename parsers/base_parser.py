"""Abstract base class for language-specific parsers."""

from abc import ABC, abstractmethod
from typing import List


class BaseParser(ABC):
    """Abstract interface for language parsers."""

    @staticmethod
    @abstractmethod
    def extract_imports(file_content: str) -> List[str]:
        """
        Extract all import statements from file content.

        Args:
            file_content: The source code as a string

        Returns:
            List of module names imported by this file
        """
        pass

    @staticmethod
    @abstractmethod
    def find_function_definitions(file_content: str) -> List[str]:
        """
        Find all function definitions in file content.

        Args:
            file_content: The source code as a string

        Returns:
            List of function names defined in this file
        """
        pass

    @staticmethod
    @abstractmethod
    def find_class_definitions(file_content: str) -> List[str]:
        """
        Find all class definitions in file content.

        Args:
            file_content: The source code as a string

        Returns:
            List of class names defined in this file
        """
        pass

    @staticmethod
    @abstractmethod
    def find_symbol_usage(file_content: str, symbol_name: str) -> bool:
        """
        Check if a symbol is referenced or called in file content.

        Args:
            file_content: The source code as a string
            symbol_name: The symbol to search for

        Returns:
            True if symbol is used in the file, False otherwise
        """
        pass
