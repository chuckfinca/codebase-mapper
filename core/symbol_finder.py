"""Symbol dependency finder for functions and classes."""

from pathlib import Path
from typing import Set, List


class SymbolNotFoundError(Exception):
    """Raised when a symbol cannot be found in the project."""
    pass


class SymbolDependencyFinder:
    """Finds symbol definitions and usages, orchestrates symbol → file traversal."""

    def __init__(self, indexer, file_finder):
        """
        Initialize the symbol dependency finder.

        Args:
            indexer: ProjectIndexer instance
            file_finder: FileDependencyFinder instance
        """
        self.indexer = indexer
        self.file_finder = file_finder

    def find_symbol_usages(self, symbol_name: str, search_in_files: Set[Path]) -> Set[Path]:
        """
        Find files that reference/call the symbol.

        Args:
            symbol_name: The symbol to search for
            search_in_files: Set of files to search in

        Returns:
            Set of file paths that use the symbol
        """
        usage_files = set()

        for file_path in search_in_files:
            parser = self.indexer._get_parser(file_path)
            if not parser:
                continue

            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    content = f.read()

                if parser.find_symbol_usage(content, symbol_name):
                    usage_files.add(file_path)

            except Exception:
                # Skip files that can't be read
                continue

        return usage_files

    def get_connected_files(
        self,
        symbol_name: str,
        symbol_type: str,
        max_depth: int,
        use_all: bool = False
    ) -> Set[Path]:
        """
        Main entry point for function/class mode.

        Depth 0: definitions
        Depth 1: usages
        Depth 2+: file-mode traversal

        Args:
            symbol_name: Name of the symbol
            symbol_type: 'function' or 'class'
            max_depth: Maximum depth to traverse
            use_all: If True, use all definitions when multiple found

        Returns:
            Set of all connected file paths
        """
        # Depth 0: Find where symbol is defined
        definition_files = self.indexer.find_symbol_definitions(symbol_name, symbol_type)

        if not definition_files:
            raise SymbolNotFoundError(f"{symbol_type.capitalize()} '{symbol_name}' not found in project")

        # Handle multiple definitions
        if len(definition_files) > 1 and not use_all:
            definition_files = self._handle_multiple_definitions(definition_files, symbol_name, symbol_type)

        result = set(definition_files)

        if max_depth == 0:
            return result

        # Depth 1: Find files that USE the symbol
        all_project_files = set(self.indexer.file_index.values())
        usage_files = self.find_symbol_usages(symbol_name, all_project_files)

        # Don't count definition as usage
        usage_files -= set(definition_files)

        result.update(usage_files)

        if max_depth == 1:
            return result

        # Depth 2+: Switch to FILE MODE for each usage file
        for usage_file in usage_files:
            file_connections = self.file_finder.get_connected_files(
                usage_file,
                max_depth - 2  # Adjust depth: we've already used 2 levels
            )
            result.update(file_connections)

        return result

    def _handle_multiple_definitions(
        self,
        definition_files: List[Path],
        symbol_name: str,
        symbol_type: str
    ) -> List[Path]:
        """
        Handle multiple definitions interactively.

        Args:
            definition_files: List of files where symbol is defined
            symbol_name: Name of the symbol
            symbol_type: Type of symbol

        Returns:
            List of selected definition files
        """
        print(f"\nFound {len(definition_files)} definitions of {symbol_type} '{symbol_name}':")

        for i, file_path in enumerate(definition_files, 1):
            rel_path = self._get_relative_path(file_path)
            line_num = self._get_definition_line(file_path, symbol_name)
            print(f"  {i}. {rel_path} (line {line_num})")

        while True:
            try:
                choice = input("\nSelect which to analyze [1-{}, or 'all']: ".format(len(definition_files)))

                if choice.lower() == 'all':
                    return definition_files

                choice_num = int(choice)
                if 1 <= choice_num <= len(definition_files):
                    return [definition_files[choice_num - 1]]
                else:
                    print(f"Please enter a number between 1 and {len(definition_files)}, or 'all'")

            except ValueError:
                print("Invalid input. Please enter a number or 'all'")
            except (KeyboardInterrupt, EOFError):
                print("\nCancelled")
                exit(0)

    def _get_relative_path(self, file_path: Path) -> str:
        """Get path relative to project root."""
        try:
            return str(file_path.relative_to(self.indexer.project_root))
        except ValueError:
            return str(file_path)

    def _get_definition_line(self, file_path: Path, symbol_name: str) -> int:
        """Find the line number where symbol is defined."""
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                for line_num, line in enumerate(f, 1):
                    if f'def {symbol_name}(' in line or f'class {symbol_name}' in line:
                        return line_num
        except Exception:
            pass
        return 0
