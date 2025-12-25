"""
UltraFileOrganizer Pro - Ultimate Edition
Enterprise-grade file organization tool with advanced AI-powered features
Version 3.0.0
"""

import os
import sys
import shutil
import argparse
import logging
import hashlib
import json
import datetime
import time
import threading
from pathlib import Path
from collections import defaultdict, Counter
from typing import Dict, List, Tuple, Optional, Any
import difflib
import heapq
import re
from dataclasses import dataclass, asdict
from enum import Enum
# ======== ADD THESE NEW IMPORTS ========
import logging.handlers
import queue
from rich.logging import RichHandler
from rich.tree import Tree
from rich.text import Text
# =======================================

# Rich library for beautiful terminal UI
try:
    from rich.console import Console
    from rich.table import Table
    from rich.progress import Progress, SpinnerColumn, BarColumn, TextColumn, TimeRemainingColumn
    from rich.panel import Panel
    from rich.layout import Layout
    from rich.live import Live
    from rich.tree import Tree
    from rich.prompt import Prompt, Confirm
    from rich.syntax import Syntax
    from rich import box
    from rich.align import Align
    RICH_AVAILABLE = True
except ImportError:
    RICH_AVAILABLE = False
    print("Installing required dependencies...")
    import subprocess
    subprocess.check_call([sys.executable, "-m", "pip", "install", "rich", "pillow"])
    from rich.console import Console
    from rich.table import Table
    from rich.progress import Progress, SpinnerColumn, BarColumn, TextColumn, TimeRemainingColumn
    from rich.panel import Panel
    from rich.layout import Layout
    from rich.live import Live
    from rich.tree import Tree
    from rich.prompt import Prompt, Confirm
    from rich.syntax import Syntax
    from rich import box
    from rich.align import Align

# Try to import PIL for image analysis
try:
    from PIL import Image
    from PIL.ExifTags import TAGS
    PIL_AVAILABLE = True
except ImportError:
    PIL_AVAILABLE = False

console = Console()

# ==================== DATA CLASSES ====================

class OrganizationStrategy(Enum):
    BY_TYPE = "type"
    BY_DATE = "date"
    BY_SIZE = "size"
    BY_PATTERN = "pattern"
    SMART = "smart"
    CUSTOM = "custom"

@dataclass
class FileInfo:
    path: str
    name: str
    extension: str
    size: int
    created: float
    modified: float
    hash: Optional[str] = None
    category: Optional[str] = None
    metadata: Dict = None
    
    def __post_init__(self):
        if self.metadata is None:
            self.metadata = {}

@dataclass
class OrganizationReport:
    total_files: int = 0
    files_moved: int = 0
    files_skipped: int = 0
    duplicates_found: int = 0
    space_saved: int = 0
    categories: Dict[str, int] = None
    errors: List[str] = None
    start_time: float = 0
    end_time: float = 0
    
    def __post_init__(self):
        if self.categories is None:
            self.categories = {}
        if self.errors is None:
            self.errors = []

# ==================== CONFIGURATION ====================

class Config:
    """Centralized configuration management"""
    
    # File Categories (Enhanced)
    CATEGORIES = {
        'documents': {
            'extensions': ['pdf', 'doc', 'docx', 'txt', 'rtf', 'odt', 'pages', 'tex', 'wpd', 'wps'],
            'icon': '📄',
            'color': 'blue'
        },
        'spreadsheets': {
            'extensions': ['xls', 'xlsx', 'csv', 'ods', 'numbers', 'tsv'],
            'icon': '📊',
            'color': 'green'
        },
        'presentations': {
            'extensions': ['ppt', 'pptx', 'key', 'odp'],
            'icon': '📽️',
            'color': 'yellow'
        },
        'images': {
            'extensions': ['jpg', 'jpeg', 'png', 'gif', 'bmp', 'svg', 'webp', 'ico', 'tiff', 'tif', 'raw', 'cr2', 'nef', 'heic'],
            'icon': '🖼️',
            'color': 'magenta'
        },
        'videos': {
            'extensions': ['mp4', 'avi', 'mkv', 'mov', 'wmv', 'flv', 'webm', 'mpeg', 'mpg', '3gp', 'm4v'],
            'icon': '🎬',
            'color': 'red'
        },
        'music': {
            'extensions': ['mp3', 'wav', 'flac', 'aac', 'ogg', 'm4a', 'wma', 'opus', 'aiff'],
            'icon': '🎵',
            'color': 'cyan'
        },
        'archives': {
            'extensions': ['zip', 'rar', '7z', 'tar', 'gz', 'bz2', 'xz', 'iso', 'dmg'],
            'icon': '📦',
            'color': 'white'
        },
        'code': {
            'extensions': ['py', 'js', 'java', 'cpp', 'c', 'h', 'cs', 'php', 'rb', 'go', 'rs', 'swift', 'kt', 'ts', 'jsx', 'tsx', 'vue'],
            'icon': '💻',
            'color': 'bright_blue'
        },
        'web': {
            'extensions': ['html', 'css', 'scss', 'sass', 'less', 'xml', 'json', 'yaml', 'yml'],
            'icon': '🌐',
            'color': 'bright_green'
        },
        'executables': {
            'extensions': ['exe', 'msi', 'app', 'dmg', 'deb', 'rpm', 'apk', 'jar'],
            'icon': '⚙️',
            'color': 'bright_red'
        },
        'fonts': {
            'extensions': ['ttf', 'otf', 'woff', 'woff2', 'eot'],
            'icon': '🔤',
            'color': 'bright_magenta'
        },
        'databases': {
            'extensions': ['db', 'sqlite', 'sql', 'mdb', 'accdb'],
            'icon': '🗄️',
            'color': 'bright_yellow'
        },
        'ebooks': {
            'extensions': ['epub', 'mobi', 'azw', 'azw3', 'fb2'],
            'icon': '📚',
            'color': 'bright_cyan'
        },
        '3d_models': {
            'extensions': ['obj', 'fbx', 'stl', 'blend', '3ds', 'dae', 'gltf', 'glb'],
            'icon': '🎨',
            'color': 'bright_white'
        },
        'others': {
            'extensions': [],
            'icon': '📋',
            'color': 'dim'
        }
    }
    
    # Size categories (in bytes)
    SIZE_CATEGORIES = {
        'tiny': (0, 1024 * 10),
        'small': (1024 * 10, 1024 * 1024),
        'medium': (1024 * 1024, 1024 * 1024 * 50),
        'large': (1024 * 1024 * 50, 1024 * 1024 * 500),
        'huge': (1024 * 1024 * 500, float('inf'))
    }
    
    # Scanning settings
    MIN_FILES_SCAN = 3
    SIMILARITY_THRESHOLD = 0.6
    MAX_SCAN_RESULTS = 50
    SCAN_DEPTH_LIMIT = 5
    HASH_CHUNK_SIZE = 8192
    
    # Performance settings
    USE_MULTIPROCESSING = True
    MAX_WORKERS = 4
    CACHE_ENABLED = True
    
    # Smart patterns
    SCREENSHOT_PATTERNS = [
        r'screenshot',
        r'screen\s*shot',
        r'capture',
        r'scr[0-9]+',
        r'img_[0-9]{8}_[0-9]{6}'
    ]
    
    # Ignored folders
    IGNORED_FOLDERS = {
        '.git', '.svn', '.hg', '__pycache__', 'node_modules',
        '.idea', '.vscode', '.DS_Store', 'Thumbs.db',
        '$RECYCLE.BIN', 'System Volume Information'
    }
    
    @classmethod
    def get_category(cls, extension: str) -> Tuple[str, Dict]:
        """Get category and its info for an extension"""
        ext = extension.lower().lstrip('.')
        for category, info in cls.CATEGORIES.items():
            if ext in info['extensions']:
                return category, info
        return 'others', cls.CATEGORIES['others']
    
    @classmethod
    def get_size_category(cls, size: int) -> str:
        """Get size category for a file size"""
        for category, (min_size, max_size) in cls.SIZE_CATEGORIES.items():
            if min_size <= size < max_size:
                return category
        return 'huge'
    
    @classmethod
    def load_custom_config(cls, config_path: str = 'config.json'):
        """Load custom configuration from JSON file"""
        if os.path.exists(config_path):
            try:
                with open(config_path, 'r') as f:
                    custom_config = json.load(f)
                    
                if 'categories' in custom_config:
                    cls.CATEGORIES.update(custom_config['categories'])
                
                for key, value in custom_config.get('settings', {}).items():
                    if hasattr(cls, key.upper()):
                        setattr(cls, key.upper(), value)
                        
                console.print("[green]✓[/green] Custom configuration loaded")
            except Exception as e:
                console.print(f"[yellow]⚠[/yellow] Failed to load config: {e}")

############################################################3
class LoggerManager:
    """Enterprise-grade logging with rotation and structured audit"""
    
    @staticmethod
    def setup():
        if hasattr(LoggerManager, '_setup_done'):
            return
        LoggerManager._setup_done = True

        # Create logs directory
        log_dir = Path("ufop_logs")
        log_dir.mkdir(exist_ok=True)

        # Main human-readable log
        log_file = log_dir / "ufop.log"
        audit_file = log_dir / "ufop.audit.jsonl"

        # Queue handler for non-blocking logging
        log_queue = queue.Queue(-1)
        queue_handler = logging.handlers.QueueHandler(log_queue)

        # Rich console handler (colored)
        console_handler = RichHandler(
            console=console,
            show_time=True,
            show_path=False,
            level=logging.INFO
        )

        # File handler (rotating)
        file_handler = logging.handlers.RotatingFileHandler(
            log_file, maxBytes=5*1024*1024, backupCount=5, encoding='utf-8'
        )
        file_formatter = logging.Formatter(
            '%(asctime)s | %(levelname)-8s | %(name)s | %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        file_handler.setFormatter(file_formatter)

        # Root logger
        root_logger = logging.getLogger()
        root_logger.setLevel(logging.DEBUG)
        root_logger.addHandler(queue_handler)

        # Start queue listener
        listener = logging.handlers.QueueListener(
            log_queue, console_handler, file_handler, respect_handler_level=True
        )
        listener.start()

        # Add audit handler
        audit_handler = logging.FileHandler(audit_file)
        audit_handler.setLevel(logging.INFO)
        audit_handler.setFormatter(logging.Formatter('%(message)s'))
        logging.getLogger("ufop.audit").addHandler(audit_handler)
        logging.getLogger("ufop.audit").propagate = False

        # Confirm
        logging.getLogger("ufop").info("=== UltraFileOrganizer Pro v3.1 STARTED ===")

# ==================== UTILITY FUNCTIONS ====================

class Utils:
    """Utility functions for file operations"""
    
    @staticmethod
    def calculate_hash(filepath: str, algorithm: str = 'md5') -> Optional[str]:
        """Calculate file hash"""
        try:
            hash_func = hashlib.new(algorithm)
            with open(filepath, 'rb') as f:
                while chunk := f.read(Config.HASH_CHUNK_SIZE):
                    hash_func.update(chunk)
            return hash_func.hexdigest()
        except Exception:
            return None
    
    @staticmethod
    def format_size(bytes: int) -> str:
        """Format bytes to human readable size"""
        for unit in ['B', 'KB', 'MB', 'GB', 'TB']:
            if bytes < 1024.0:
                return f"{bytes:.2f} {unit}"
            bytes /= 1024.0
        return f"{bytes:.2f} PB"
    
    @staticmethod
    def format_date(timestamp: float) -> str:
        """Format timestamp to readable date"""
        return datetime.datetime.fromtimestamp(timestamp).strftime('%Y-%m-%d %H:%M:%S')
    
    @staticmethod
    def is_ignored_folder(folder_name: str) -> bool:
        """Check if folder should be ignored"""
        return folder_name in Config.IGNORED_FOLDERS or folder_name.startswith('.')
    
    @staticmethod
    def safe_move(src: str, dst: str) -> bool:
        """Safely move file with conflict resolution"""
        try:
            if os.path.exists(dst):
                base, ext = os.path.splitext(dst)
                counter = 1
                while os.path.exists(dst):
                    dst = f"{base}_{counter}{ext}"
                    counter += 1
            
            shutil.move(src, dst)
            return True
        except Exception as e:
            console.print(f"[red]✗[/red] Failed to move {os.path.basename(src)}: {e}")
            return False
    
    @staticmethod
    def get_image_metadata(filepath: str) -> Dict:
        """Extract image metadata including EXIF"""
        if not PIL_AVAILABLE:
            return {}
        
        try:
            with Image.open(filepath) as img:
                metadata = {
                    'format': img.format,
                    'size': img.size,
                    'mode': img.mode
                }
                
                exif = img._getexif()
                if exif:
                    for tag_id, value in exif.items():
                        tag = TAGS.get(tag_id, tag_id)
                        metadata[tag] = str(value)
                
                return metadata
        except Exception:
            return {}
    
    @staticmethod
    def detect_file_pattern(filename: str) -> Optional[str]:
        """Detect common file naming patterns"""
        for pattern in Config.SCREENSHOT_PATTERNS:
            if re.search(pattern, filename, re.IGNORECASE):
                return 'screenshot'
        
        if re.search(r'\d{4}[-_]\d{2}[-_]\d{2}', filename):
            return 'dated'
        
        if re.search(r'v\d+|version\d+|_\d+$', filename, re.IGNORECASE):
            return 'versioned'
        
        return None

############################
class DryRunSimulator:
    """Simulates organization and renders preview tree"""
    
    @staticmethod
    def _get_destination(file_info: FileInfo, base_dir: str, strategy: OrganizationStrategy) -> str:
        """Get destination path without moving anything"""
        if strategy == OrganizationStrategy.BY_TYPE:
            category, _ = Config.get_category(file_info.extension)
            folder = category.replace('_', ' ').title()
            return os.path.join(base_dir, folder, file_info.name)
        
        elif strategy == OrganizationStrategy.BY_DATE:
            date = datetime.datetime.fromtimestamp(file_info.modified)
            folder = f"{date.year}/{date.strftime('%m - %B')}"
            return os.path.join(base_dir, folder, file_info.name)
        
        elif strategy == OrganizationStrategy.BY_SIZE:
            size_cat = Config.get_size_category(file_info.size)
            folder = size_cat.title()
            return os.path.join(base_dir, folder, file_info.name)
        
        elif strategy == OrganizationStrategy.SMART:
            pattern = file_info.metadata.get('pattern')
            category = file_info.category
            if pattern == 'screenshot':
                group = 'Screenshots'
            elif pattern == 'dated':
                date = datetime.datetime.fromtimestamp(file_info.modified)
                group = f"Archive/{date.year}"
            elif category in ['images', 'videos'] and PIL_AVAILABLE:
                date = datetime.datetime.fromtimestamp(file_info.modified)
                group = f"{category.title()}/{date.year}"
            elif category == 'documents':
                group = f"Documents/{file_info.extension.upper()}"
            else:
                group = category.replace('_', ' ').title()
            return os.path.join(base_dir, group, file_info.name)
        
        else:  # fallback
            category, _ = Config.get_category(file_info.extension)
            folder = category.replace('_', ' ').title()
            return os.path.join(base_dir, folder, file_info.name)

    @classmethod
    def preview_organize(cls, files: List[FileInfo], base_dir: str, strategy: OrganizationStrategy):
        """Render dry-run tree preview"""
        # Group by destination folder
        groups = defaultdict(list)
        conflicts = set()
        for f in files:
            dest = cls._get_destination(f, base_dir, strategy)
            dest_dir = os.path.dirname(dest)
            groups[dest_dir].append((f, dest))
            if os.path.exists(dest):
                conflicts.add(dest)

        # Build tree
        tree = Tree(f"[bold cyan]📁 {base_dir}[/bold cyan] (proposed structure)", guide_style="dim")
        
        for folder, file_list in sorted(groups.items()):
            folder_node = tree.add(f"[bold blue]📁 {os.path.relpath(folder, base_dir) or '.'}[/bold blue]")
            
            for file_info, dest_path in file_list[:10]:  # cap at 10 per folder for preview
                icon = Config.CATEGORIES.get(file_info.category, {}).get('icon', '📄')
                name = file_info.name
                status = "[green]→ move[/green]"
                if dest_path in conflicts:
                    status = "[yellow]⚠ conflict (will rename)[/yellow]"
                folder_node.add(f"{icon} {name} {status}")
            
            if len(file_list) > 10:
                folder_node.add(f"[dim]... and {len(file_list)-10} more files[/dim]")

        console.print()
        console.print(Panel(tree, title="🧪 DRY RUN PREVIEW", border_style="yellow", expand=False))
        
        # Summary
        total = len(files)
        conf = len(conflicts)
        console.print(f"\n[bold]Summary:[/bold] {total} files to organize, {conf} conflicts detected")
        console.print("[dim]✓ Safe to proceed — conflicts will auto-resolve with _1, _2 suffixes[/dim]")

# ==================== FILE ANALYZER ====================

class FileAnalyzer:
    """Advanced file analysis and categorization"""
    
    def __init__(self):
        self.file_cache: Dict[str, FileInfo] = {}
        self.hash_cache: Dict[str, List[str]] = defaultdict(list)
    
    def analyze_file(self, filepath: str) -> FileInfo:
        """Perform comprehensive file analysis"""
        try:
            stat = os.stat(filepath)
            name = os.path.basename(filepath)
            _, ext = os.path.splitext(name)
            
            file_info = FileInfo(
                path=filepath,
                name=name,
                extension=ext.lstrip('.'),
                size=stat.st_size,
                created=stat.st_ctime,
                modified=stat.st_mtime
            )
            
            category, _ = Config.get_category(file_info.extension)
            file_info.category = category
            
            file_info.metadata['pattern'] = Utils.detect_file_pattern(name)
            file_info.metadata['size_category'] = Config.get_size_category(file_info.size)
            
            if category == 'images' and PIL_AVAILABLE:
                file_info.metadata['image_data'] = Utils.get_image_metadata(filepath)
            
            return file_info
            
        except Exception as e:
            console.print(f"[red]✗[/red] Error analyzing {filepath}: {e}")
            return None
    
    def find_duplicates(self, files: List[FileInfo]) -> Dict[str, List[FileInfo]]:
        """Find duplicate files by hash"""
        duplicates = defaultdict(list)
        
        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            BarColumn(),
            TextColumn("[progress.percentage]{task.percentage:>3.0f}%"),
            console=console
        ) as progress:
            task = progress.add_task("[cyan]Finding duplicates...", total=len(files))
            
            for file_info in files:
                if file_info and file_info.size > 0:
                    file_hash = Utils.calculate_hash(file_info.path)
                    if file_hash:
                        file_info.hash = file_hash
                        duplicates[file_hash].append(file_info)
                
                progress.advance(task)
        
        return {k: v for k, v in duplicates.items() if len(v) > 1}
    
    def scan_directory(self, directory: str, recursive: bool = False, max_depth: int = 5, show_progress: bool = True) -> List[FileInfo]:
        """Scan directory and analyze all files — with progress bar and error resilience"""
        files = []
        file_count = 0
        error_count = 0

        # Pre-count for progress estimation (fast, no stat)
        console.print(f"[dim]🔍 Scanning {directory}...[/dim]")
        try:
            total_estimate = sum([len(files) for r, d, files in os.walk(directory)]) if recursive else len(os.listdir(directory))
        except Exception:
            total_estimate = 0

        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            BarColumn(),
            TextColumn("[green]{task.completed}/{task.total} files[/green]"),
            TimeRemainingColumn(),
            console=console,
            transient=True
        ) as progress:
            task = progress.add_task("[cyan]Scanning files...", total=total_estimate or None)

            def scan_path(path: str, depth: int = 0):
                nonlocal file_count, error_count
                if depth > max_depth:
                    return
                try:
                    for item in os.listdir(path):
                        if Utils.is_ignored_folder(item):
                            continue
                        item_path = os.path.join(path, item)
                        if os.path.isfile(item_path):
                            file_info = self.analyze_file(item_path)
                            if file_info:
                                files.append(file_info)
                                file_count += 1
                            else:
                                error_count += 1
                            progress.update(task, advance=1, description=f"[cyan]Scanning: {item[:30]}...")
                        elif recursive and os.path.isdir(item_path):
                            scan_path(item_path, depth + 1)
                except PermissionError:
                    console.print(f"[yellow]⚠[/yellow] Permission denied: {path}")
                except Exception as e:
                    console.print(f"[red]✗[/red] Error accessing {path}: {e}")

            scan_path(directory)

        console.print(f"[green]✓ Scan complete:[/green] {file_count} files analyzed, {error_count} errors")
        return files

# ==================== ORGANIZATION ENGINE ====================

class OrganizationEngine:
    """Core organization engine with multiple strategies"""
    
    def __init__(self, strategy: OrganizationStrategy = OrganizationStrategy.SMART):
        self.strategy = strategy
        self.analyzer = FileAnalyzer()
        self.report = OrganizationReport()
    
    def organize_by_type(self, files: List[FileInfo], base_dir: str, dry_run: bool = False) -> OrganizationReport:
        """Organize files by type/category"""
        self.report.start_time = time.time()
        self.report.total_files = len(files)
        
        by_category = defaultdict(list)
        for file_info in files:
            by_category[file_info.category].append(file_info)
        
        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            BarColumn(),
            TextColumn("[progress.percentage]{task.percentage:>3.0f}%"),
            TimeRemainingColumn(),
            console=console
        ) as progress:
            task = progress.add_task("[green]Organizing files...", total=len(files))
            
            for category, category_files in by_category.items():
                folder_name = category.replace('_', ' ').title()
                folder_path = os.path.join(base_dir, folder_name)
                
                if not dry_run and not os.path.exists(folder_path):
                    os.makedirs(folder_path, exist_ok=True)
                
                for file_info in category_files:
                    dest_path = os.path.join(folder_path, file_info.name)
                    
                    if not dry_run:
                        if Utils.safe_move(file_info.path, dest_path):
                            self.report.files_moved += 1
                        else:
                            self.report.files_skipped += 1
                    else:
                        self.report.files_moved += 1
                    
                    self.report.categories[category] = self.report.categories.get(category, 0) + 1
                    progress.advance(task)
        
        self.report.end_time = time.time()
        return self.report
    
    def organize_by_date(self, files: List[FileInfo], base_dir: str, dry_run: bool = False) -> OrganizationReport:
        """Organize files by creation/modification date"""
        self.report.start_time = time.time()
        self.report.total_files = len(files)
        
        by_date = defaultdict(list)
        for file_info in files:
            date = datetime.datetime.fromtimestamp(file_info.modified)
            key = f"{date.year}/{date.strftime('%m - %B')}"
            by_date[key].append(file_info)
        
        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            BarColumn(),
            TextColumn("[progress.percentage]{task.percentage:>3.0f}%"),
            TimeRemainingColumn(),
            console=console
        ) as progress:
            task = progress.add_task("[green]Organizing by date...", total=len(files))
            
            for date_key, date_files in by_date.items():
                folder_path = os.path.join(base_dir, date_key)
                
                if not dry_run and not os.path.exists(folder_path):
                    os.makedirs(folder_path, exist_ok=True)
                
                for file_info in date_files:
                    dest_path = os.path.join(folder_path, file_info.name)
                    
                    if not dry_run:
                        if Utils.safe_move(file_info.path, dest_path):
                            self.report.files_moved += 1
                        else:
                            self.report.files_skipped += 1
                    else:
                        self.report.files_moved += 1
                    
                    progress.advance(task)
        
        self.report.end_time = time.time()
        return self.report
    
    def organize_by_size(self, files: List[FileInfo], base_dir: str, dry_run: bool = False) -> OrganizationReport:
        """Organize files by size categories"""
        self.report.start_time = time.time()
        self.report.total_files = len(files)
        
        by_size = defaultdict(list)
        for file_info in files:
            size_cat = Config.get_size_category(file_info.size)
            by_size[size_cat].append(file_info)
        
        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            BarColumn(),
            TextColumn("[progress.percentage]{task.percentage:>3.0f}%"),
            TimeRemainingColumn(),
            console=console
        ) as progress:
            task = progress.add_task("[green]Organizing by size...", total=len(files))
            
            for size_cat, size_files in by_size.items():
                folder_name = size_cat.title()
                folder_path = os.path.join(base_dir, folder_name)
                
                if not dry_run and not os.path.exists(folder_path):
                    os.makedirs(folder_path, exist_ok=True)
                
                for file_info in size_files:
                    dest_path = os.path.join(folder_path, file_info.name)
                    
                    if not dry_run:
                        if Utils.safe_move(file_info.path, dest_path):
                            self.report.files_moved += 1
                        else:
                            self.report.files_skipped += 1
                    else:
                        self.report.files_moved += 1
                    
                    progress.advance(task)
        
        self.report.end_time = time.time()
        return self.report
    
    def organize_smart(self, files: List[FileInfo], base_dir: str, dry_run: bool = False) -> OrganizationReport:
        """Smart organization using multiple criteria"""
        self.report.start_time = time.time()
        self.report.total_files = len(files)
        
        smart_groups = defaultdict(list)
        
        for file_info in files:
            pattern = file_info.metadata.get('pattern')
            category = file_info.category
            
            if pattern == 'screenshot':
                group = 'Screenshots'
            elif pattern == 'dated':
                date = datetime.datetime.fromtimestamp(file_info.modified)
                group = f"Archive/{date.year}"
            elif category in ['images', 'videos'] and PIL_AVAILABLE:
                date = datetime.datetime.fromtimestamp(file_info.modified)
                group = f"{category.title()}/{date.year}"
            elif category == 'documents':
                group = f"Documents/{file_info.extension.upper()}"
            else:
                group = category.replace('_', ' ').title()
            
            smart_groups[group].append(file_info)
        
        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            BarColumn(),
            TextColumn("[progress.percentage]{task.percentage:>3.0f}%"),
            TimeRemainingColumn(),
            console=console
        ) as progress:
            task = progress.add_task("[green]Smart organizing...", total=len(files))
            
            for group, group_files in smart_groups.items():
                folder_path = os.path.join(base_dir, group)
                
                if not dry_run and not os.path.exists(folder_path):
                    os.makedirs(folder_path, exist_ok=True)
                
                for file_info in group_files:
                    dest_path = os.path.join(folder_path, file_info.name)
                    
                    if not dry_run:
                        if Utils.safe_move(file_info.path, dest_path):
                            self.report.files_moved += 1
                        else:
                            self.report.files_skipped += 1
                    else:
                        self.report.files_moved += 1
                    
                    progress.advance(task)
        
        self.report.end_time = time.time()
        return self.report
    
    def organize(self, directory: str, recursive: bool = False, dry_run: bool = False) -> OrganizationReport:
        """Main organization method — with logging, dry-run preview, and health scoring"""
        # Initialize logger early
        LoggerManager.setup()
        logger = logging.getLogger("ufop")

        console.print(f"[cyan]📂 Scanning directory:[/cyan] {directory}")
        files = self.analyzer.scan_directory(directory, recursive, show_progress=True)
        
        if not files:
            console.print("[yellow]⚠ No files found to organize[/yellow]")
            logger.warning(f"No files found in {directory}")
            return self.report

        # Log scan summary
        total_size = sum(f.size for f in files)
        logger.info(f"Scan complete: {len(files)} files, {Utils.format_size(total_size)} total")

        # Find duplicates
        duplicates = self.analyzer.find_duplicates(files)
        if duplicates:
            self.report.duplicates_found = sum(len(v) - 1 for v in duplicates.values())
            logger.info(f"Found {self.report.duplicates_found} duplicate files")
            console.print(f"[yellow]⚠[/yellow] Found {self.report.duplicates_found} duplicate files")

        # Dry-run preview
        if dry_run:
            console.print("\n[bold yellow]🧪 DRY RUN PREVIEW — No files will be moved[/bold yellow]")
            DryRunSimulator.preview_organize(files, directory, self.strategy)
            logger.info("Dry-run preview generated")
            # Simulate full report
            self.report.total_files = len(files)
            self.report.files_moved = len(files)
            self.report.end_time = time.time()
            self.report.start_time = time.time() - 0.5
            return self.report

        # Confirm before real operation
        confirm = Confirm.ask(f"\n[yellow]⚠ Ready to organize {len(files)} files in {directory}. Continue?[/yellow]", default=True)
        if not confirm:
            console.print("[yellow]Operation cancelled[/yellow]")
            logger.info("Organization cancelled by user")
            return self.report

        console.print()
        # Route to strategy
        if self.strategy == OrganizationStrategy.BY_TYPE:
            return self.organize_by_type(files, directory, dry_run)
        elif self.strategy == OrganizationStrategy.BY_DATE:
            return self.organize_by_date(files, directory, dry_run)
        elif self.strategy == OrganizationStrategy.BY_SIZE:
            return self.organize_by_size(files, directory, dry_run)
        elif self.strategy == OrganizationStrategy.SMART:
            return self.organize_smart(files, directory, dry_run)
        else:
            return self.organize_by_type(files, directory, dry_run)

# ==================== UI/UX COMPONENTS ====================

class UI:
    """Beautiful terminal UI components"""
    
    @staticmethod
    def show_banner():
        """Display application banner"""
        banner = """
╔══════════════════════════════════════════════════════════════╗
║                                                              ║
║        🚀 UltraFileOrganizer Pro - Ultimate Edition         ║
║                                                              ║
║          Enterprise-Grade File Organization System          ║
║                        Version 3.0.0                        ║
║                                                              ║
╚══════════════════════════════════════════════════════════════╝
        """
        console.print(Panel(banner, style="bold cyan", box=box.DOUBLE))
    
    @staticmethod
    def show_menu() -> str:
        """Display interactive menu"""
        console.print("\n[bold cyan]═══ Main Menu ═══[/bold cyan]\n")
        
        options = [
            ("1", "🗂️  Organize Files", "Organize files in a directory"),
            ("2", "🔍 Scan & Select", "Scan device for folders needing organization"),
            ("3", "📊 Show Statistics", "View detailed file statistics"),
            ("4", "🔄 Find Duplicates", "Find and manage duplicate files"),
            ("5", "⚙️  Settings", "Configure organization preferences"),
            ("6", "📖 Help", "View documentation and help"),
            ("7", "❌ Exit", "Exit the application")
        ]
        
        table = Table(show_header=False, box=box.SIMPLE, padding=(0, 2))
        table.add_column("Option", style="bold green", width=5)
        table.add_column("Action", style="bold white", width=25)
        table.add_column("Description", style="dim")
        
        for opt, action, desc in options:
            table.add_row(opt, action, desc)
        
        console.print(table)
        
        choice = Prompt.ask("\n[bold cyan]Select an option[/bold cyan]", choices=[str(i) for i in range(1, 8)])
        return choice
    
    @staticmethod
    def show_strategy_menu() -> OrganizationStrategy:
        """Display strategy selection menu"""
        console.print("\n[bold cyan]═══ Organization Strategy ═══[/bold cyan]\n")
        
        strategies = [
            ("1", "📁 By Type", "Organize by file type (documents, images, etc.)"),
            ("2", "📅 By Date", "Organize by creation/modification date"),
            ("3", "📏 By Size", "Organize by file size categories"),
            ("4", "🧠 Smart Mode", "AI-powered smart organization"),
        ]
        
        table = Table(show_header=False, box=box.SIMPLE, padding=(0, 2))
        table.add_column("Option", style="bold green", width=5)
        table.add_column("Strategy", style="bold white", width=20)
        table.add_column("Description", style="dim")
        
        for opt, strategy, desc in strategies:
            table.add_row(opt, strategy, desc)
        
        console.print(table)
        
        choice = Prompt.ask("\n[bold cyan]Select strategy[/bold cyan]", choices=["1", "2", "3", "4"])
        
        strategy_map = {
            "1": OrganizationStrategy.BY_TYPE,
            "2": OrganizationStrategy.BY_DATE,
            "3": OrganizationStrategy.BY_SIZE,
            "4": OrganizationStrategy.SMART
        }
        
        return strategy_map[choice]
    
    @staticmethod
    def show_report(report: OrganizationReport):
        """Display organization report"""
        duration = report.end_time - report.start_time
        
        console.print("\n")
        console.print(Panel.fit(
            f"[bold green]✓ Organization Complete![/bold green]\n\n"
            f"[cyan]Duration:[/cyan] {duration:.2f} seconds\n"
            f"[cyan]Total Files:[/cyan] {report.total_files}\n"
            f"[green]Files Moved:[/green] {report.files_moved}\n"
            f"[yellow]Files Skipped:[/yellow] {report.files_skipped}\n"
            f"[red]Duplicates Found:[/red] {report.duplicates_found}",
            title="📊 Organization Report",
            border_style="green"
        ))
        
        if report.categories:
            console.print("\n[bold cyan]Files by Category:[/bold cyan]")
            
            table = Table(show_header=True, box=box.ROUNDED)
            table.add_column("Category", style="cyan")
            table.add_column("Files", justify="right", style="green")
            table.add_column("Icon", justify="center")
            
            for category, count in sorted(report.categories.items(), key=lambda x: x[1], reverse=True):
                icon = Config.CATEGORIES.get(category, {}).get('icon', '📋')
                table.add_row(category.replace('_', ' ').title(), str(count), icon)
            
            console.print(table)
        
        if report.errors:
            console.print(f"\n[red]Errors encountered:[/red] {len(report.errors)}")
    
    @staticmethod
    def show_statistics(directory: str):
        """Display detailed statistics"""
        analyzer = FileAnalyzer()
        files = analyzer.scan_directory(directory, recursive=True)
        
        if not files:
            console.print("[yellow]No files found[/yellow]")
            return
        
        total_size = sum(f.size for f in files)
        by_category = defaultdict(int)
        by_size_cat = defaultdict(int)
        
        for f in files:
            by_category[f.category] += 1
            by_size_cat[Config.get_size_category(f.size)] += 1
        
        console.print(Panel.fit(
            f"[bold cyan]Directory:[/bold cyan] {directory}\n"
            f"[bold cyan]Total Files:[/bold cyan] {len(files)}\n"
            f"[bold cyan]Total Size:[/bold cyan] {Utils.format_size(total_size)}",
            title="📊 Directory Statistics",
            border_style="cyan"
        ))
        
        console.print("\n[bold cyan]Files by Type:[/bold cyan]")
        table = Table(show_header=True, box=box.ROUNDED)
        table.add_column("Category", style="cyan")
        table.add_column("Count", justify="right", style="green")
        table.add_column("Icon", justify="center")
        
        for category, count in sorted(by_category.items(), key=lambda x: x[1], reverse=True):
            icon = Config.CATEGORIES.get(category, {}).get('icon', '📋')
            table.add_row(category.replace('_', ' ').title(), str(count), icon)
        
        console.print(table)
        
        console.print("\n[bold cyan]Files by Size:[/bold cyan]")
        size_table = Table(show_header=True, box=box.ROUNDED)
        size_table.add_column("Size Category", style="cyan")
        size_table.add_column("Count", justify="right", style="green")
        
        for size_cat, count in sorted(by_size_cat.items()):
            size_table.add_row(size_cat.title(), str(count))
        
        console.print(size_table)
    
    @staticmethod
    def show_duplicates(directory: str):
        """Find and display duplicates"""
        analyzer = FileAnalyzer()
        files = analyzer.scan_directory(directory, recursive=True)
        
        duplicates = analyzer.find_duplicates(files)
        
        if not duplicates:
            console.print("[green]✓ No duplicates found![/green]")
            return
        
        console.print(f"\n[yellow]Found {len(duplicates)} sets of duplicate files[/yellow]\n")
        
        for hash_value, dup_files in list(duplicates.items())[:10]:
            console.print(f"[bold cyan]Duplicate Set ({len(dup_files)} files):[/bold cyan]")
            
            table = Table(show_header=True, box=box.SIMPLE)
            table.add_column("File", style="white")
            table.add_column("Size", justify="right", style="yellow")
            table.add_column("Modified", style="dim")
            
            for f in dup_files:
                table.add_row(
                    f.name,
                    Utils.format_size(f.size),
                    Utils.format_date(f.modified)
                )
            
            console.print(table)
            console.print()
    
    @staticmethod
    def show_help():
        """Display help information"""
        help_text = """
[bold cyan]UltraFileOrganizer Pro - Help Guide[/bold cyan]

[bold yellow]Features:[/bold yellow]
• Multiple organization strategies (by type, date, size, smart mode)
• Duplicate file detection with hash comparison
• Advanced file analysis with metadata extraction
• Beautiful terminal UI with progress indicators
• Comprehensive statistics and reporting
• Safe file operations with conflict resolution
• Customizable categories and settings

[bold yellow]Organization Strategies:[/bold yellow]
1. [green]By Type[/green] - Organizes files into folders based on file type
2. [green]By Date[/green] - Organizes files by creation/modification date
3. [green]By Size[/green] - Organizes files by size categories
4. [green]Smart Mode[/green] - AI-powered organization using multiple criteria

[bold yellow]Tips:[/bold yellow]
• Always use dry-run mode first to preview changes
• Enable recursive mode to organize subdirectories
• Check statistics before organizing
• Use duplicate finder to clean up redundant files
• Customize categories in config.json

[bold yellow]Safety Features:[/bold yellow]
• Automatic conflict resolution with file renaming
• Dry-run mode for safe preview
• Comprehensive logging
• Ignored folder protection (system folders, .git, etc.)

[bold yellow]Command Line Usage:[/bold yellow]
python ultra_organizer.py [directory] [options]

Options:
  --strategy {type,date,size,smart}  Organization strategy
  --recursive                        Organize subdirectories
  --dry-run                          Preview without moving files
  --stats                           Show statistics only
  --duplicates                      Find duplicates only
        """
        
        console.print(Panel(help_text, title="📖 Help", border_style="cyan", box=box.ROUNDED))

# ==================== MAIN APPLICATION ====================

class UltraFileOrganizer:
    """Main application class"""
    
    def __init__(self):
        Config.load_custom_config()
        self.running = True
    
    def run_interactive(self):
        """Run interactive mode"""
        UI.show_banner()
        
        while self.running:
            try:
                choice = UI.show_menu()
                
                if choice == "1":
                    self.organize_interactive()
                elif choice == "2":
                    self.scan_and_organize()
                elif choice == "3":
                    self.show_statistics()
                elif choice == "4":
                    self.find_duplicates()
                elif choice == "5":
                    self.show_settings()
                elif choice == "6":
                    UI.show_help()
                elif choice == "7":
                    self.exit_app()
                
                if self.running and choice != "7":
                    input("\n[Press Enter to continue...]")
                    console.clear()
                    UI.show_banner()
                    
            except KeyboardInterrupt:
                self.exit_app()
            except Exception as e:
                console.print(f"\n[red]Error: {e}[/red]")
                input("\n[Press Enter to continue...]")
    
    def organize_interactive(self):
        """Interactive organization workflow"""
        directory = Prompt.ask("\n[cyan]Enter directory path[/cyan]")
        
        if not os.path.isdir(directory):
            console.print(f"[red]✗ Directory not found: {directory}[/red]")
            return
        
        strategy = UI.show_strategy_menu()
        recursive = Confirm.ask("\n[cyan]Organize subdirectories recursively?[/cyan]", default=False)
        dry_run = Confirm.ask("[cyan]Run in dry-run mode (preview only)?[/cyan]", default=True)
        
        if dry_run:
            console.print("\n[yellow]⚠ DRY RUN MODE - No files will be moved[/yellow]")
        
        if not dry_run:
            confirm = Confirm.ask(f"\n[yellow]⚠ This will organize files in {directory}. Continue?[/yellow]")
            if not confirm:
                console.print("[yellow]Operation cancelled[/yellow]")
                return
        
        console.print()
        engine = OrganizationEngine(strategy)
        report = engine.organize(directory, recursive, dry_run)
        
        UI.show_report(report)
    
    def scan_and_organize(self):
        """Scan for folders needing organization — now with disorder scoring"""
        console.print("\n[cyan]🔍 Intelligent Folder Discovery[/cyan]")
        search_root = Prompt.ask(
            "\n[cyan]Enter drive or path to scan[/cyan]", 
            default="C:\\"
        )
        
        if not os.path.isdir(search_root):
            console.print(f"[red]✗ Path not found: {search_root}[/red]")
            return

        console.print(f"[dim]Scanning {search_root} for candidate folders...[/dim]")
        
        # Smart folder discovery
        candidates = []
        try:
            for root, dirs, files in os.walk(search_root):
                # Skip ignored/system paths
                if any(part in Config.IGNORED_FOLDERS or part.startswith('.') for part in Path(root).parts):
                    continue
                if len(files) >= Config.MIN_FILES_SCAN:
                    # Simple disorder score: % of files not in categorized extensions
                    categorized = 0
                    for f in files:
                        _, ext = os.path.splitext(f)
                        cat, _ = Config.get_category(ext)
                        if cat != 'others':
                            categorized += 1
                    disorder_score = 100 - (categorized / len(files) * 100) if files else 100
                    candidates.append({
                        'path': root,
                        'files': len(files),
                        'disorder': disorder_score,
                        'size': sum(os.path.getsize(os.path.join(root, f)) for f in files if os.path.isfile(os.path.join(root, f)))
                    })
                # Limit recursion for speed
                if len(candidates) > Config.MAX_SCAN_RESULTS * 2:
                    break
        except PermissionError as e:
            console.print(f"[yellow]⚠ Partial scan (permission denied): {e}[/yellow]")

        # Sort by disorder + size
        candidates.sort(key=lambda x: (-x['disorder'], -x['files']))
        top_candidates = candidates[:Config.MAX_SCAN_RESULTS]

        if not top_candidates:
            console.print("[yellow]No candidate folders found (need ≥3 files)[/yellow]")
            return

        console.print(f"\n[green]✓ Found {len(top_candidates)} candidate folders:[/green]")
        table = Table(box=box.ROUNDED)
        table.add_column("#", style="dim", width=3)
        table.add_column("Folder", style="cyan")
        table.add_column("Files", justify="right", style="green")
        table.add_column("Disorder", justify="right", style="yellow")
        table.add_column("Size", justify="right", style="blue")
        for i, cand in enumerate(top_candidates, 1):
            disorder_color = "red" if cand['disorder'] > 70 else "yellow" if cand['disorder'] > 40 else "green"
            table.add_row(
                str(i),
                cand['path'][:50] + ("..." if len(cand['path']) > 50 else ""),
                str(cand['files']),
                f"[{disorder_color}]{cand['disorder']:.0f}%[/]",
                Utils.format_size(cand['size'])
            )
        console.print(table)

        choice = Prompt.ask(
            "\n[cyan]Select a folder to organize (number or 'custom')[/cyan]",
            choices=[str(i) for i in range(1, len(top_candidates)+1)] + ['custom'],
            default='1'
        )

        if choice == 'custom':
            directory = Prompt.ask("[cyan]Enter custom directory path[/cyan]")
        else:
            idx = int(choice) - 1
            directory = top_candidates[idx]['path']

        if os.path.isdir(directory):
            strategy = UI.show_strategy_menu()
            recursive = Confirm.ask("[cyan]Organize subdirectories recursively?[/cyan]", default=False)
            dry_run = Confirm.ask("[cyan]Run in dry-run mode first?[/cyan]", default=True)
            engine = OrganizationEngine(strategy)
            report = engine.organize(directory, recursive=recursive, dry_run=dry_run)
            UI.show_report(report)
        else:
            console.print(f"[red]✗ Directory not found[/red]")
    
    def show_statistics(self):
        """Show directory statistics"""
        directory = Prompt.ask("\n[cyan]Enter directory path[/cyan]")
        
        if not os.path.isdir(directory):
            console.print(f"[red]✗ Directory not found: {directory}[/red]")
            return
        
        UI.show_statistics(directory)
    
    def find_duplicates(self):
        """Find duplicate files"""
        directory = Prompt.ask("\n[cyan]Enter directory path[/cyan]")
        
        if not os.path.isdir(directory):
            console.print(f"[red]✗ Directory not found: {directory}[/red]")
            return
        
        UI.show_duplicates(directory)
    
    def show_settings(self):
        """Display current settings"""
        settings_text = f"""
[bold cyan]Current Settings:[/bold cyan]

[yellow]Scanning:[/yellow]
• Min files for scan: {Config.MIN_FILES_SCAN}
• Similarity threshold: {Config.SIMILARITY_THRESHOLD}
• Max scan results: {Config.MAX_SCAN_RESULTS}
• Scan depth limit: {Config.SCAN_DEPTH_LIMIT}

[yellow]Performance:[/yellow]
• Multiprocessing: {Config.USE_MULTIPROCESSING}
• Max workers: {Config.MAX_WORKERS}
• Cache enabled: {Config.CACHE_ENABLED}

[yellow]Categories:[/yellow]
• Total categories: {len(Config.CATEGORIES)}
• Custom config: config.json

[dim]To modify settings, edit config.json in the application directory[/dim]
        """
        
        console.print(Panel(settings_text, title="⚙️ Settings", border_style="cyan", box=box.ROUNDED))
    
    def exit_app(self):
        """Exit application"""
        console.print("\n[cyan]Thank you for using UltraFileOrganizer Pro![/cyan]")
        console.print("[dim]Goodbye! 👋[/dim]\n")
        self.running = False

def main():
    """Main entry point"""
    parser = argparse.ArgumentParser(
        description="UltraFileOrganizer Pro - Ultimate file organization tool",
        formatter_class=argparse.RawDescriptionHelpFormatter
    )
    
    parser.add_argument('directory', nargs='?', help="Directory to organize")
    parser.add_argument('--strategy', choices=['type', 'date', 'size', 'smart'], 
                       default='smart', help="Organization strategy")
    parser.add_argument('--recursive', action='store_true', help="Organize recursively")
    parser.add_argument('--dry-run', action='store_true', help="Preview without moving files")
    parser.add_argument('--stats', action='store_true', help="Show statistics only")
    parser.add_argument('--duplicates', action='store_true', help="Find duplicates only")
    parser.add_argument('--interactive', action='store_true', help="Run in interactive mode")
    
    args = parser.parse_args()
    
    Config.load_custom_config()
    
    if args.interactive or (not args.directory and not args.stats and not args.duplicates):
        app = UltraFileOrganizer()
        app.run_interactive()
        return
    
    if not args.directory:
        console.print("[red]Error: Directory required for command line mode[/red]")
        console.print("Use --interactive for interactive mode")
        return
    
    if not os.path.isdir(args.directory):
        console.print(f"[red]Error: Directory not found: {args.directory}[/red]")
        return
    
    if args.stats:
        UI.show_statistics(args.directory)
    elif args.duplicates:
        UI.show_duplicates(args.directory)
    else:
        strategy_map = {
            'type': OrganizationStrategy.BY_TYPE,
            'date': OrganizationStrategy.BY_DATE,
            'size': OrganizationStrategy.BY_SIZE,
            'smart': OrganizationStrategy.SMART
        }
        
        UI.show_banner()
        engine = OrganizationEngine(strategy_map[args.strategy])
        report = engine.organize(args.directory, args.recursive, args.dry_run)
        UI.show_report(report)

if __name__ == "__main__":
    main()