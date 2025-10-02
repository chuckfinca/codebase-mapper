"""Git commit analyzer for extracting changed files."""

import subprocess
from pathlib import Path
from typing import List, Set


class GitAnalyzer:
    """Analyzes git commits and extracts file changes."""

    def __init__(self, project_root: Path):
        """
        Initialize the git analyzer.

        Args:
            project_root: Root directory of the git repository
        """
        self.project_root = Path(project_root).resolve()

    def get_changed_files(self, commit_hash: str) -> List[Path]:
        """
        Return list of files modified in commit.

        Args:
            commit_hash: Git commit hash

        Returns:
            List of absolute paths to files changed in the commit
        """
        try:
            # Run git diff-tree to get changed files
            result = subprocess.run(
                ['git', 'diff-tree', '--no-commit-id', '--name-only', '-r', commit_hash],
                cwd=self.project_root,
                capture_output=True,
                text=True,
                check=True
            )

            # Parse output and convert to absolute paths
            changed_files = []
            for line in result.stdout.strip().split('\n'):
                if line:
                    file_path = self.project_root / line.strip()
                    # Only include files that exist (not deleted)
                    if file_path.exists():
                        changed_files.append(file_path)

            return changed_files

        except subprocess.CalledProcessError as e:
            raise Exception(f"Failed to get changed files for commit {commit_hash}: {e.stderr}")

    def find_inter_commit_connections(
        self,
        changed_files: List[Path],
        indexer
    ) -> Set[Path]:
        """
        Find files that connect changed files to each other.
        Used with --trace-commit-links flag.

        Args:
            changed_files: List of files changed in the commit
            indexer: ProjectIndexer instance

        Returns:
            Set of files that provide connections between changed files
        """
        connections = set()

        for file_a in changed_files:
            imports_a = indexer.get_imports(file_a)

            for file_b in changed_files:
                if file_a == file_b:
                    continue

                # Check if file_a imports file_b
                module_b = indexer._file_to_module(file_b)
                if module_b and module_b in imports_a:
                    connections.add(file_a)
                    connections.add(file_b)

                # Also check if file_a's imports match file_b's module path
                for imported_module in imports_a:
                    resolved_file = indexer.resolve_module_to_file(imported_module, file_a)
                    if resolved_file == file_b:
                        connections.add(file_a)
                        connections.add(file_b)

        return connections
