#!/usr/bin/env python3
"""Codebase Mapper - CLI tool for tracing code relationships."""

import argparse
import sys
from pathlib import Path

from core.indexer import ProjectIndexer
from core.file_finder import FileDependencyFinder
from core.symbol_finder import SymbolDependencyFinder, SymbolNotFoundError
from core.git_analyzer import GitAnalyzer


def find_project_root(start_path: Path = None) -> Path:
    """Find project root by looking for .git directory."""
    if start_path is None:
        start_path = Path.cwd()

    current = start_path.resolve()

    while current != current.parent:
        if (current / '.git').exists():
            return current
        current = current.parent

    # If no .git found, use current directory
    return start_path.resolve()


def format_output(files: set, project_root: Path, full_paths: bool, include_start: bool, start_files: set = None) -> list:
    """Format output file list."""
    # Remove start files if requested
    if not include_start and start_files:
        files = files - start_files

    # Convert to relative or absolute paths
    if full_paths:
        file_list = [str(f) for f in files]
    else:
        file_list = []
        for f in files:
            try:
                file_list.append(str(f.relative_to(project_root)))
            except ValueError:
                file_list.append(str(f))

    # Sort alphabetically, case-insensitive
    file_list.sort(key=lambda x: x.lower())

    return file_list


def main():
    parser = argparse.ArgumentParser(
        description='Codebase Mapper - Trace code relationships and dependencies',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  mapper --file src/utils.py --depth 2
  mapper --function calculate_score --depth 3
  mapper --class UserModel --depth 2 --full-paths
  mapper --commit abc123 --depth 1
        """
    )

    # Mode selection (mutually exclusive)
    mode_group = parser.add_mutually_exclusive_group(required=True)
    mode_group.add_argument('--file', metavar='PATH', help='Start from a specific file')
    mode_group.add_argument('--function', metavar='NAME', help='Start from a function definition')
    mode_group.add_argument('--class', metavar='NAME', dest='class_name', help='Start from a class definition')
    mode_group.add_argument('--commit', metavar='HASH', help='Start from a git commit')

    # Options
    parser.add_argument('--depth', type=int, default=2, help='Maximum depth to traverse (default: 2)')
    parser.add_argument('--project-root', metavar='PATH', help='Project directory (default: auto-detect via git root)')
    parser.add_argument('--full-paths', action='store_true', help='Output full paths instead of relative paths')
    parser.add_argument('--exclude', metavar='PATTERNS', help='Comma-separated glob patterns to exclude')
    parser.add_argument('--no-cache', action='store_true', help='Force rebuild of project index')
    parser.add_argument('--all', action='store_true', help='Non-interactive mode: use all definitions if multiple found')
    parser.add_argument('--trace-commit-links', action='store_true', help='(Commit mode only) Include inter-file connections')
    parser.add_argument('--include-start', action='store_true', default=True, help='Include starting file(s) in output (default: True)')
    parser.add_argument('--no-include-start', action='store_false', dest='include_start', help='Exclude starting file(s) from output')

    args = parser.parse_args()

    # Determine project root
    if args.project_root:
        project_root = Path(args.project_root).resolve()
    else:
        project_root = find_project_root()

    if not project_root.exists():
        print(f"Error: Project root not found: {project_root}", file=sys.stderr)
        sys.exit(1)

    # Parse exclude patterns
    exclude_patterns = []
    if args.exclude:
        exclude_patterns = [p.strip() for p in args.exclude.split(',')]

    # Initialize indexer
    indexer = ProjectIndexer(project_root, exclude_patterns=exclude_patterns)

    # Load or build index
    if not args.no_cache and indexer.load_from_cache():
        pass  # Already loaded
    else:
        indexer.build_index()
        indexer.save_to_cache()

    # Initialize finders
    file_finder = FileDependencyFinder(indexer)
    symbol_finder = SymbolDependencyFinder(indexer, file_finder)

    # Execute based on mode
    try:
        if args.file:
            # File mode
            file_path = Path(args.file).resolve()
            if not file_path.exists():
                print(f"Error: File not found: {file_path}", file=sys.stderr)
                sys.exit(1)

            connected_files = file_finder.get_connected_files(file_path, args.depth)
            start_files = {file_path}

        elif args.function:
            # Function mode
            connected_files = symbol_finder.get_connected_files(
                args.function,
                'function',
                args.depth,
                use_all=args.all
            )
            # Start files are the definition files
            start_files = set(indexer.find_symbol_definitions(args.function))

        elif args.class_name:
            # Class mode
            connected_files = symbol_finder.get_connected_files(
                args.class_name,
                'class',
                args.depth,
                use_all=args.all
            )
            # Start files are the definition files
            start_files = set(indexer.find_symbol_definitions(args.class_name))

        elif args.commit:
            # Commit mode
            git_analyzer = GitAnalyzer(project_root)

            try:
                changed_files = git_analyzer.get_changed_files(args.commit)
            except Exception as e:
                print(f"Error: {e}", file=sys.stderr)
                sys.exit(1)

            if not changed_files:
                print(f"No files found in commit {args.commit}", file=sys.stderr)
                sys.exit(1)

            # Default behavior: treat each changed file independently
            connected_files = set(changed_files)

            for changed_file in changed_files:
                file_connections = file_finder.get_connected_files(changed_file, args.depth)
                connected_files.update(file_connections)

            # With --trace-commit-links, add inter-file connections
            if args.trace_commit_links:
                inter_connections = git_analyzer.find_inter_commit_connections(changed_files, indexer)
                connected_files.update(inter_connections)

            start_files = set(changed_files)

        else:
            parser.print_help()
            sys.exit(1)

        # Format and output results
        output_files = format_output(
            connected_files,
            project_root,
            args.full_paths,
            args.include_start,
            start_files
        )

        for file in output_files:
            print(file)

    except SymbolNotFoundError as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)

    except KeyboardInterrupt:
        print("\nCancelled", file=sys.stderr)
        sys.exit(130)

    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == '__main__':
    main()
