"""File dependency finder using BFS traversal."""

from pathlib import Path
from typing import Set
from collections import deque


class FileDependencyFinder:
    """Performs BFS traversal based on import relationships."""

    def __init__(self, indexer):
        """
        Initialize the file dependency finder.

        Args:
            indexer: ProjectIndexer instance
        """
        self.indexer = indexer

    def get_connected_files(self, start_file: Path, max_depth: int) -> Set[Path]:
        """
        BFS traversal following imports bidirectionally.

        Args:
            start_file: Starting file path
            max_depth: Maximum depth to traverse

        Returns:
            Set of all connected file paths
        """
        visited = set()
        result = {start_file}
        current_level = {start_file}

        for depth in range(max_depth):
            next_level = set()

            for file_path in current_level:
                # Forward: what this file imports
                imports = self.indexer.get_imports(file_path)
                forward_files = set()

                for module in imports:
                    resolved_file = self.indexer.resolve_module_to_file(module, file_path)
                    if resolved_file:
                        forward_files.add(resolved_file)

                # Reverse: what imports this file
                reverse_files = self.indexer.get_files_importing(file_path)

                # Combine forward and reverse
                next_level.update(forward_files | reverse_files)

            # Remove already visited files
            next_level -= visited
            visited.update(next_level)
            result.update(next_level)
            current_level = next_level

            # Stop if no more connections
            if not next_level:
                break

        return result
