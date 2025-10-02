# Codebase Mapper

A command-line tool that traces code relationships and outputs a flat list of all files connected to a starting point (file, function, class, or git commit).

## Features

- **File Mode**: Trace all files connected through import relationships
- **Function Mode**: Find where a function is used and trace the module impact
- **Class Mode**: Find where a class is used and trace the module impact
- **Commit Mode**: Analyze the impact of all files changed in a commit
- **Multi-Language Support**: Python, JavaScript/TypeScript, Swift
- **Intelligent Caching**: Fast re-runs with automatic cache invalidation
- **Bidirectional Traversal**: Follows imports in both directions

## Installation

1. Clone or download this repository
2. Install dependencies:

```bash
pip install -r requirements.txt
```

## Usage

### File Mode

Find all files connected to a specific file through imports:

```bash
./mapper.py --file src/utils.py --depth 2
```

### Function Mode

Find where a function is used and trace the impact:

```bash
./mapper.py --function calculate_score --depth 3
```

### Class Mode

Find where a class is used and trace the impact:

```bash
./mapper.py --class UserModel --depth 2
```

### Commit Mode

Analyze the impact of files changed in a git commit:

```bash
./mapper.py --commit abc123 --depth 1
```

Add `--trace-commit-links` to include files that connect changed files:

```bash
./mapper.py --commit abc123 --depth 1 --trace-commit-links
```

## Options

- `--depth N` - Maximum depth to traverse (default: 2)
- `--project-root PATH` - Project directory (default: auto-detect via git root)
- `--full-paths` - Output full paths instead of relative paths
- `--exclude PATTERNS` - Comma-separated glob patterns to exclude (e.g., `"tests/*,node_modules/*"`)
- `--no-cache` - Force rebuild of project index
- `--all` - Non-interactive mode: use all definitions if multiple found
- `--include-start / --no-include-start` - Include/exclude starting file(s) in output (default: include)

## How It Works

### Depth Logic

**File Mode:**
- Depth 0: The specified file
- Depth 1: Files that import this file + files this file imports
- Depth 2+: Repeat for each new file (bidirectional)

**Function/Class Mode:**
- Depth 0: File(s) where symbol is defined
- Depth 1: All files that call/reference the symbol
- Depth 2+: For each file from Depth 1, apply File Mode logic

**Commit Mode:**
- Default: Run File Mode for each changed file independently
- With `--trace-commit-links`: Include files that directly connect changed files

### Caching

The tool builds an index of your project on first run and caches it in `.mapper/`. The cache is automatically invalidated when files change. Add `.mapper/` to your `.gitignore`.

## Known Limitations

The current version uses regex-based parsing, which has some limitations:

- Cannot reliably handle aliased imports (`import pandas as pd`)
- May produce false positives for variable names matching function names
- Misses complex destructuring imports in JavaScript
- Cannot distinguish between different usage types (call vs reference)

These limitations are acceptable for dependency analysis. A future version (v2.0) will migrate to AST-based parsing for 100% accuracy.

## Supported Languages

- **Python** (.py)
- **JavaScript/TypeScript** (.js, .ts, .jsx, .tsx)
- **Swift** (.swift)

Additional languages can be easily added by implementing the `BaseParser` interface.

## Examples

### Find all files affected by a utility module

```bash
./mapper.py --file src/utils/helpers.py --depth 2
```

### Find where a critical function is used

```bash
./mapper.py --function process_payment --depth 3 --full-paths
```

### Analyze commit impact for code review

```bash
./mapper.py --commit HEAD --depth 1
```

### Find connections in a multi-file commit

```bash
./mapper.py --commit abc123 --depth 2 --trace-commit-links
```

### Exclude test files from analysis

```bash
./mapper.py --file src/models.py --depth 2 --exclude "tests/*,*_test.py"
```

## Development

### Project Structure

```
codebase-mapper/
├── mapper.py              # CLI entry point
├── core/
│   ├── indexer.py         # Project indexing & cache management
│   ├── file_finder.py     # File-based import traversal
│   ├── symbol_finder.py   # Symbol search & usage detection
│   └── git_analyzer.py    # Git commit analysis
├── parsers/
│   ├── base_parser.py     # Abstract parser interface
│   ├── python_parser.py   # Python-specific patterns
│   ├── js_parser.py       # JavaScript/TypeScript patterns
│   └── swift_parser.py    # Swift patterns
└── requirements.txt
```

### Adding a New Language

1. Create a new parser in `parsers/` extending `BaseParser`
2. Implement the four required methods:
   - `extract_imports()`
   - `find_function_definitions()`
   - `find_class_definitions()`
   - `find_symbol_usage()`
3. Register the parser in `core/indexer.py`:

```python
PARSERS = {
    '.ext': YourParser,
}
```

4. Add the extension to `INDEXED_EXTENSIONS`

## Future Enhancements

- **v2.0: AST-based parsing** for maximum accuracy
- Visual output: Generate dependency graphs with Graphviz
- Watch mode: Re-run on file changes
- IDE integration: VS Code extension
- Web UI: Interactive graph exploration

## License

MIT

## Contributing

Contributions welcome! Please submit issues and pull requests on GitHub.
