# SmartFileOrganizer

A professional file organization tool that automatically categorizes and moves files into appropriate folders based on their extensions.

## Features

- **Automatic Categorization**: Organizes files into categories like music, videos, images, documents, etc.
- **Advanced Pattern Learning**: Learns from existing folder structures to organize files intelligently.
- **Smart Directory Resolution**: Finds similar folder names if exact match not found.
- **Device Scanning**: Scans your device for folders that need organization.
- **Recursive Organization**: Optionally organize files in subdirectories.
- **Dry Run Mode**: Preview changes without actually moving files.
- **Undo Functionality**: Revert the last organization operation.
- **Custom Configuration**: Extend categories via config.json.
- **Statistics Display**: Show file counts by category.
- **Test Environment Creation**: Generate random test files for testing.
- **Comprehensive Logging**: Detailed logs and summary reports.
- **Colorful Interface**: Enhanced user experience with colored output.
- **JSON Output**: Get structured results in JSON format.

## Installation

1. Ensure Python 3.6+ is installed.
2. Download `SmartFileOrganizer.py` and place it in a folder.
3. (Optional) Create `config.json` for custom categories and options.

## Usage

```bash
# Organize current directory
python SmartFileOrganizer.py

# Organize specific directory
python SmartFileOrganizer.py "C:\Path\To\Folder"

# Search for folder by name
python SmartFileOrganizer.py FolderName

# Scan device for folders needing organization
python SmartFileOrganizer.py --scan

# Recursive organization
python SmartFileOrganizer.py --recursive "C:\Path\To\Folder"

# Preview changes (dry run)
python SmartFileOrganizer.py --dry-run "C:\Path\To\Folder"

# Undo last operation
python SmartFileOrganizer.py --undo "C:\Path\To\Folder"

# Show file statistics
python SmartFileOrganizer.py --stats "C:\Path\To\Folder"

# Advanced organization (learns from existing patterns)
python SmartFileOrganizer.py --advanced "C:\Path\To\Folder"

# Advanced with custom depth
python SmartFileOrganizer.py --advanced --depth 5 "C:\Path\To\Folder"

# JSON output
python SmartFileOrganizer.py --json "C:\Path\To\Folder"

# Create test environment
python SmartFileOrganizer.py --create-test-env

# Show version
python SmartFileOrganizer.py --version
```

## Configuration

Create a `config.json` file in the same directory as the script to customize behavior:

```json
{
  "categories": {
    "custom": ["ext1", "ext2"],
    "backup": ["bak", "backup"]
  },
  "options": {
    "min_files_for_scan": 3,
    "similarity_threshold": 0.6,
    "max_scan_results": 20,
    "max_search_results": 20,
    "scan_depth_limit": 3,
    "log_level": "INFO",
    "test_env_dirs": 3,
    "test_env_files_per_dir": 15,
    "enable_colors": true,
    "advanced_depth": 3,
    "default_advanced": false
  },
  "test_tool": {
    "script": "make_random_files.py",
    "default_num_files": 20,
    "default_file_size": 0
  }
}
```

## Categories

- **Music**: mp3, wav, flac, aac, ogg, m4a
- **Videos**: mp4, avi, mkv, mov, wmv, flv, webm
- **Images**: jpg, jpeg, png, gif, bmp, tiff, webp, svg
- **Documents**: doc, docx, txt, rtf, odt, pdf
- **Spreadsheets**: xls, xlsx, csv, ods
- **Presentations**: ppt, pptx, odp
- **Archives**: zip, rar, 7z, tar, gz, bz2
- **Executables**: exe, msi, bat, cmd, sh, jar
- **Code**: py, js, html, css, java, cpp, c, php, rb
- **Fonts**: ttf, otf, woff, woff2
- **Others**: All unrecognized extensions

## Advanced Features

### Pattern Learning Organization

The `--advanced` mode learns from existing directory structures to determine where files should be organized. It scans the target directory and its subdirectories (up to the specified depth) to find patterns of where different file types are stored.

For example, if you have a folder structure like:
```
MyFiles/
├── documents/
│   ├── report.docx
│   └── notes.txt
├── images/
│   ├── photo.jpg
│   └── diagram.png
└── music/
    └── song.mp3
```

The advanced scanner will learn that `.docx` and `.txt` files go in `documents/`, `.jpg` and `.png` in `images/`, etc.

### JSON Output

Use `--json` to get results in JSON format:
```json
{
  "Moved": [
    {
      "filename": "file.txt",
      "source": "source/path",
      "destination": "destination/path"
    }
  ],
  "NotMoved": ["file.unknown"]
}
```

This is useful for scripting and integration with other tools.

## Output

- **Logs**: Saved in `logs/` directory with timestamps.
- **Summary**: `organization_summary.txt` in organized folder.
- **Undo Info**: `.undo.json` for reverting changes.

## Library Usage

You can import and use SmartFileOrganizer as a Python library:

```python
from SmartFileOrganizer import organize_directory

# Basic organization
result = organize_directory("/path/to/folder")

# Advanced pattern learning
result = organize_directory("/path/to/folder", advanced=True)

# With options
result = organize_directory("/path/to/folder", advanced=True, recursive=True, depth=5, json_output=True)
```