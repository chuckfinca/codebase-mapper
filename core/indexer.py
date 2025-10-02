"""Project indexer for building and maintaining file/import/symbol indices."""

import json
import os
from pathlib import Path
from typing import Dict, List, Optional, Set
from datetime import datetime

from parsers.python_parser import PythonParser
from parsers.js_parser import JSParser
from parsers.swift_parser import SwiftParser
from parsers.base_parser import BaseParser


class ProjectIndexer:
    """Builds and maintains indices for project files, imports, and symbols."""

    # Language to parser mapping
    PARSERS: Dict[str, BaseParser] = {
        '.py': PythonParser,
        '.js': JSParser,
        '.ts': JSParser,
        '.tsx': JSParser,
        '.jsx': JSParser,
        '.swift': SwiftParser,
    }

    # File extensions to index
    INDEXED_EXTENSIONS = {'.py', '.js', '.ts', '.tsx', '.jsx', '.swift'}

    def __init__(self, project_root: Path, cache_dir: str = '.mapper', exclude_patterns: Optional[List[str]] = None):
        """
        Initialize the project indexer.

        Args:
            project_root: Root directory of the project
            cache_dir: Directory name for cache storage (relative to project_root)
            exclude_patterns: List of glob patterns to exclude from indexing
        """
        self.project_root = Path(project_root).resolve()
        self.cache_dir = self.project_root / cache_dir
        self.exclude_patterns = exclude_patterns or []

        # Indices
        self.file_index: Dict[str, Path] = {}  # module_name -> file_path
        self.import_cache: Dict[Path, List[str]] = {}  # file_path -> [imported_modules]
        self.symbol_index: Dict[str, List[Path]] = {}  # symbol_name -> [file_paths]

        # Reverse import lookup
        self.reverse_imports: Dict[Path, Set[Path]] = {}  # file_path -> {files_that_import_it}

    def build_index(self) -> None:
        """Scan project and build all indices."""
        print(f"Indexing project at {self.project_root}...")

        for file_path in self._scan_project_files():
            self._index_file(file_path)

        # Build reverse import index
        self._build_reverse_imports()

        print(f"Indexed {len(self.file_index)} files")

    def _scan_project_files(self) -> List[Path]:
        """Scan project for all indexable source files."""
        files = []

        for root, dirs, filenames in os.walk(self.project_root):
            # Skip cache directory
            if '.mapper' in dirs:
                dirs.remove('.mapper')
            # Skip common exclude patterns
            if 'node_modules' in dirs:
                dirs.remove('node_modules')
            if '__pycache__' in dirs:
                dirs.remove('__pycache__')
            if '.git' in dirs:
                dirs.remove('.git')
            if 'venv' in dirs:
                dirs.remove('venv')
            if '.venv' in dirs:
                dirs.remove('.venv')

            for filename in filenames:
                file_path = Path(root) / filename
                if file_path.suffix in self.INDEXED_EXTENSIONS:
                    # Check exclude patterns
                    if not self._is_excluded(file_path):
                        files.append(file_path)

        return files

    def _is_excluded(self, file_path: Path) -> bool:
        """Check if file matches any exclude patterns."""
        for pattern in self.exclude_patterns:
            if file_path.match(pattern):
                return True
        return False

    def _index_file(self, file_path: Path) -> None:
        """Index a single file: extract imports and symbols."""
        parser = self._get_parser(file_path)
        if not parser:
            return

        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()

            # Extract imports
            imports = parser.extract_imports(content)
            self.import_cache[file_path] = imports

            # Extract symbols (functions and classes)
            functions = parser.find_function_definitions(content)
            classes = parser.find_class_definitions(content)

            for func in functions:
                if func not in self.symbol_index:
                    self.symbol_index[func] = []
                self.symbol_index[func].append(file_path)

            for cls in classes:
                if cls not in self.symbol_index:
                    self.symbol_index[cls] = []
                self.symbol_index[cls].append(file_path)

            # Add to file index
            module_name = self._file_to_module(file_path)
            if module_name:
                self.file_index[module_name] = file_path

        except Exception as e:
            print(f"Warning: Failed to index {file_path}: {e}")

    def _get_parser(self, file_path: Path) -> Optional[BaseParser]:
        """Get the appropriate parser for a file."""
        return self.PARSERS.get(file_path.suffix)

    def _file_to_module(self, file_path: Path) -> Optional[str]:
        """Convert file path to module name."""
        try:
            # Get relative path from project root
            rel_path = file_path.relative_to(self.project_root)

            # Remove file extension
            parts = list(rel_path.parts)
            parts[-1] = parts[-1].rsplit('.', 1)[0]

            # Handle __init__.py
            if parts[-1] == '__init__':
                parts = parts[:-1]

            # Convert to module name
            module_name = '.'.join(parts)
            return module_name if module_name else None

        except ValueError:
            return None

    def _build_reverse_imports(self) -> None:
        """Build reverse import index (which files import each file)."""
        for file_path, imports in self.import_cache.items():
            for imported_module in imports:
                imported_file = self.resolve_module_to_file(imported_module, file_path)
                if imported_file:
                    if imported_file not in self.reverse_imports:
                        self.reverse_imports[imported_file] = set()
                    self.reverse_imports[imported_file].add(file_path)

    def resolve_module_to_file(self, module_name: str, from_file: Optional[Path] = None) -> Optional[Path]:
        """
        Convert module name to absolute file path.

        Args:
            module_name: The module to resolve
            from_file: The file doing the importing (for relative imports)

        Returns:
            Absolute path to the module file, or None if not found
        """
        # Handle relative imports
        if module_name.startswith('.'):
            if not from_file:
                return None
            return self._resolve_relative_import(module_name, from_file)

        # Direct lookup in file index
        if module_name in self.file_index:
            return self.file_index[module_name]

        # Try to find in submodules
        for indexed_module, file_path in self.file_index.items():
            if indexed_module.startswith(module_name + '.'):
                # Return the __init__.py of the package
                package_init = file_path.parent / '__init__.py'
                if package_init.exists():
                    return package_init

        return None

    def _resolve_relative_import(self, module_name: str, from_file: Path) -> Optional[Path]:
        """Resolve relative import (e.g., from . import foo, from .. import bar)."""
        # Count the number of dots
        dots = len(module_name) - len(module_name.lstrip('.'))
        remaining = module_name[dots:].lstrip('.')

        # Start from the directory of the importing file
        current_dir = from_file.parent

        # Go up one directory for each dot beyond the first
        for _ in range(dots - 1):
            current_dir = current_dir.parent
            if current_dir == self.project_root.parent:
                return None  # Gone too far up

        # If there's a remaining module name, resolve it
        if remaining:
            target_parts = remaining.split('.')
            target_path = current_dir / '/'.join(target_parts)

            # Try as a file
            for ext in self.INDEXED_EXTENSIONS:
                file_path = Path(str(target_path) + ext)
                if file_path.exists():
                    return file_path

            # Try as a package
            package_init = target_path / '__init__.py'
            if package_init.exists():
                return package_init
        else:
            # Just dots, refers to __init__.py in the package
            package_init = current_dir / '__init__.py'
            if package_init.exists():
                return package_init

        return None

    def get_imports(self, file_path: Path) -> List[str]:
        """Return list of modules imported by file."""
        return self.import_cache.get(file_path, [])

    def get_files_importing(self, file_path: Path) -> Set[Path]:
        """Return files that import the given file (reverse lookup)."""
        return self.reverse_imports.get(file_path, set())

    def find_symbol_definitions(self, symbol_name: str, symbol_type: Optional[str] = None) -> List[Path]:
        """
        Return files where symbol is defined.

        Args:
            symbol_name: Name of the symbol to find
            symbol_type: Type of symbol ('function' or 'class'), or None for any

        Returns:
            List of file paths where symbol is defined
        """
        return self.symbol_index.get(symbol_name, [])

    def get_defined_symbols(self, file_path: Path) -> Dict[str, List[str]]:
        """Return {'functions': [...], 'classes': [...]} for file."""
        parser = self._get_parser(file_path)
        if not parser:
            return {'functions': [], 'classes': []}

        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()

            return {
                'functions': parser.find_function_definitions(content),
                'classes': parser.find_class_definitions(content)
            }
        except Exception:
            return {'functions': [], 'classes': []}

    def load_from_cache(self) -> bool:
        """Load indices from cache if valid."""
        if not self.cache_dir.exists():
            return False

        try:
            # Load metadata
            metadata_file = self.cache_dir / 'metadata.json'
            if not metadata_file.exists():
                return False

            with open(metadata_file, 'r') as f:
                metadata = json.load(f)

            # Simple cache validation: check if any file has changed
            if not self._is_cache_valid(metadata):
                return False

            # Load indices
            with open(self.cache_dir / 'file_index.json', 'r') as f:
                file_index_data = json.load(f)
                self.file_index = {k: Path(v) for k, v in file_index_data.items()}

            with open(self.cache_dir / 'import_cache.json', 'r') as f:
                import_cache_data = json.load(f)
                self.import_cache = {Path(k): v for k, v in import_cache_data.items()}

            with open(self.cache_dir / 'symbol_index.json', 'r') as f:
                symbol_index_data = json.load(f)
                self.symbol_index = {k: [Path(p) for p in v] for k, v in symbol_index_data.items()}

            # Rebuild reverse imports
            self._build_reverse_imports()

            print("Loaded index from cache")
            return True

        except Exception as e:
            print(f"Failed to load cache: {e}")
            return False

    def save_to_cache(self) -> None:
        """Persist indices to disk."""
        self.cache_dir.mkdir(exist_ok=True)

        # Save indices
        with open(self.cache_dir / 'file_index.json', 'w') as f:
            file_index_data = {k: str(v) for k, v in self.file_index.items()}
            json.dump(file_index_data, f, indent=2)

        with open(self.cache_dir / 'import_cache.json', 'w') as f:
            import_cache_data = {str(k): v for k, v in self.import_cache.items()}
            json.dump(import_cache_data, f, indent=2)

        with open(self.cache_dir / 'symbol_index.json', 'w') as f:
            symbol_index_data = {k: [str(p) for p in v] for k, v in self.symbol_index.items()}
            json.dump(symbol_index_data, f, indent=2)

        # Save metadata
        metadata = {
            'last_scan': datetime.now().isoformat(),
            'file_count': len(self.file_index),
            'file_mtimes': {str(fp): os.path.getmtime(fp) for fp in self.import_cache.keys()}
        }

        with open(self.cache_dir / 'metadata.json', 'w') as f:
            json.dump(metadata, f, indent=2)

        print("Saved index to cache")

    def _is_cache_valid(self, metadata: dict) -> bool:
        """Check if cache is still valid."""
        file_mtimes = metadata.get('file_mtimes', {})

        # Check if all cached files still exist and haven't changed
        for file_path_str, cached_mtime in file_mtimes.items():
            file_path = Path(file_path_str)
            if not file_path.exists():
                return False
            if os.path.getmtime(file_path) != cached_mtime:
                return False

        # Check if there are new files
        current_files = set(self._scan_project_files())
        cached_files = set(Path(fp) for fp in file_mtimes.keys())

        if current_files != cached_files:
            return False

        return True
