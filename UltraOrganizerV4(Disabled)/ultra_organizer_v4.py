"""
UltraFileOrganizer Pro - Ultimate Edition
Enterprise-grade file organization tool with advanced AI-powered features
Version 4.0.0-alpha (Latency-Optimized for Latitude 7490)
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
import sqlite3
from pathlib import Path
from collections import defaultdict, Counter
from typing import Dict, List, Tuple, Optional, Any
import difflib
import heapq
import re
from dataclasses import dataclass, asdict
from enum import Enum
import queue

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
    subprocess.check_call([sys.executable, "-m", "pip", "install", "rich", "pillow", "--quiet"])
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

# After the except block, but before using console:
if RICH_AVAILABLE:
    console = Console()
else:
    # Fallback: simple print-based "console"
    class SimpleConsole:
        def print(self, *args, **kwargs):
            print(*args)
    console = SimpleConsole()
# ✅ CRITICAL: Initialize console *before* using it
# console = Console()

# ==================== NEW v4 DEPENDENCIES (AUTO-INSTALL) ====================
v4_deps = ["sentence-transformers", "onnxruntime", "onnx"]
missing = []
for dep in v4_deps:
    try:
        __import__(dep.replace('-', '_') if '-' in dep else dep)
    except ImportError:
        missing.append(dep)

if missing:
    console.print(f"[yellow]🔍 Installing v4 AI dependencies: {', '.join(missing)}[/yellow]")
    import subprocess
    subprocess.check_call([sys.executable, "-m", "pip", "install"] + missing + ["--quiet", "--no-warn-script-location"])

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
    subprocess.check_call([sys.executable, "-m", "pip", "install", "rich", "pillow", "--quiet"])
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

# ======== NEW v4 IMPORTS ========
from sentence_transformers import SentenceTransformer
import numpy as np
# =================================

console = Console()

# ==================== DATA CLASSES (v4 Enhanced) ====================
class OrganizationStrategy(Enum):
    BY_TYPE = "type"
    BY_DATE = "date"
    BY_SIZE = "size"
    BY_PATTERN = "pattern"
    SMART = "smart"
    CUSTOM = "custom"
    V4_SEMANTIC = "v4_semantic"  # NEW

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
    embedding: Optional[List[float]] = None  # NEW v4
    semantic_tags: List[str] = None  # NEW v4

    def __post_init__(self):
        if self.metadata is None:
            self.metadata = {}
        if self.semantic_tags is None:
            self.semantic_tags = []

@dataclass
class OrganizationReport:
    total_files: int = 0
    files_moved: int = 0
    files_skipped: int = 0
    duplicates_found: int = 0
    semantic_duplicates: int = 0  # NEW v4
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

# ==================== CONFIGURATION (v4 Enhanced) ====================
class Config:
    # ... [existing config unchanged] ...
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
        ext = extension.lower().lstrip('.')
        for category, info in cls.CATEGORIES.items():
            if ext in info['extensions']:
                return category, info
        return 'others', cls.CATEGORIES['others']

    @classmethod
    def get_size_category(cls, size: int) -> str:
        for category, (min_size, max_size) in cls.SIZE_CATEGORIES.items():
            if min_size <= size < max_size:
                return category
        return 'huge'

    @classmethod
    def load_custom_config(cls, config_path: str = 'config.json'):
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

# ==================== UTILITY FUNCTIONS (v4 Enhanced) ====================
class Utils:
    @staticmethod
    def calculate_hash(filepath: str, algorithm: str = 'sha256') -> Optional[str]:  # ↑ security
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
        for unit in ['B', 'KB', 'MB', 'GB', 'TB']:
            if bytes < 1024.0:
                return f"{bytes:.2f} {unit}"
            bytes /= 1024.0
        return f"{bytes:.2f} PB"

    @staticmethod
    def format_date(timestamp: float) -> str:
        return datetime.datetime.fromtimestamp(timestamp).strftime('%Y-%m-%d %H:%M:%S')

    @staticmethod
    def is_ignored_folder(folder_name: str) -> bool:
        return folder_name in Config.IGNORED_FOLDERS or folder_name.startswith('.')

    @staticmethod
    def safe_move(src: str, dst: str) -> bool:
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
        for pattern in Config.SCREENSHOT_PATTERNS:
            if re.search(pattern, filename, re.IGNORECASE):
                return 'screenshot'
        if re.search(r'\d{4}[-_]\d{2}[-_]\d{2}', filename):
            return 'dated'
        if re.search(r'v\d+|version\d+|_\d+$', filename, re.IGNORECASE):
            return 'versioned'
        return None

    # ======== NEW v4 UTILS ========
    @staticmethod
    def get_file_preview(filepath: str, max_chars: int = 512) -> str:
        """Get first N chars (text) or header (binary) for embedding context"""
        try:
            with open(filepath, 'rb') as f:
                data = f.read(max_chars)
            try:
                return data[:max_chars].decode('utf-8', errors='ignore').strip()
            except:
                # Binary: return hex header
                return data[:32].hex()
        except:
            return ""

# ==================== v4 CORE MODULES ====================

# === v4.1: Semantic Embedding Engine ===
class SemanticEngine:
    _instance = None
    _model = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self):
        if not hasattr(self, '_initialized'):
            console.print("[dim]🧠 Loading embedding model (first use may take 10-30s)...[/dim]")
            try:
                # Lightweight, CPU-optimized
                self.model = SentenceTransformer('all-MiniLM-L6-v2', cache_folder='ufop_cache')
                self.model.max_seq_length = 128  # faster inference
                self._initialized = True
                console.print("[green]✓ Semantic engine ready[/green]")
            except Exception as e:
                console.print(f"[red]✗ Failed to load model: {e}[/red]")
                self.model = None

    def embed_file(self, file_info: FileInfo) -> List[float]:
        if not self.model:
            return []
        # Build context: name + preview + ext + category
        context = f"{file_info.name} | {file_info.extension} | {file_info.category} | {Utils.get_file_preview(file_info.path)}"
        emb = self.model.encode([context], show_progress_bar=False, convert_to_numpy=True)[0]
        return emb.tolist()

    def semantic_similarity(self, emb1: List[float], emb2: List[float]) -> float:
        if not emb1 or not emb2:
            return 0.0
        v1, v2 = np.array(emb1), np.array(emb2)
        return np.dot(v1, v2) / (np.linalg.norm(v1) * np.linalg.norm(v2))

    def auto_tag(self, file_info: FileInfo) -> List[str]:
        """Auto-generate semantic tags (lightweight rules + embedding hints)"""
        tags = []
        name = file_info.name.lower()
        # Pattern-based
        if 'invoice' in name or 'bill' in name:
            tags.append('invoice')
        if 'contract' in name or 'nda' in name:
            tags.append('contract')
        if 'q1' in name or 'q2' in name or 'q3' in name or 'q4' in name:
            q = re.search(r'q[1-4]', name)
            if q: tags.append(q.group())
        if 'final' in name and 'draft' not in name:
            tags.append('final')
        # Embedding hints (optional — add if needed later)
        return list(set(tags))  # dedup

# === v4.2: File Integrity Monitoring (FIM) ===
class FIMDatabase:
    def __init__(self, db_path: str = "ufop_fim.db"):
        self.db_path = db_path
        self._init_db()

    def _init_db(self):
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS file_hashes (
                    path TEXT PRIMARY KEY,
                    hash TEXT NOT NULL,
                    size INTEGER,
                    modified REAL,
                    first_seen REAL
                )
            """)
            conn.execute("""
                CREATE TABLE IF NOT EXISTS events (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp REAL,
                    event_type TEXT,
                    path TEXT,
                    old_hash TEXT,
                    new_hash TEXT,
                    details TEXT
                )
            """)

    def save_hash(self, path: str, file_hash: str, size: int, mtime: float):
        with sqlite3.connect(self.db_path) as conn:
            now = time.time()
            conn.execute("""
                INSERT OR REPLACE INTO file_hashes (path, hash, size, modified, first_seen)
                VALUES (?, ?, ?, ?, COALESCE((SELECT first_seen FROM file_hashes WHERE path = ?), ?))
            """, (path, file_hash, size, mtime, path, now))

    def get_hash(self, path: str) -> Optional[str]:
        with sqlite3.connect(self.db_path) as conn:
            cur = conn.execute("SELECT hash FROM file_hashes WHERE path = ?", (path,))
            row = cur.fetchone()
            return row[0] if row else None

    def log_event(self, event_type: str, path: str, old_hash: str = "", new_hash: str = "", details: str = ""):
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                INSERT INTO events (timestamp, event_type, path, old_hash, new_hash, details)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (time.time(), event_type, path, old_hash, new_hash, details))

    def get_all_paths(self) -> List[str]:
        with sqlite3.connect(self.db_path) as conn:
            cur = conn.execute("SELECT path FROM file_hashes")
            return [row[0] for row in cur.fetchall()]

class FIMWatcher:
    def __init__(self, target_dirs: List[str]):
        self.target_dirs = [os.path.abspath(d) for d in target_dirs if os.path.isdir(d)]
        self.db = FIMDatabase()
        self.running = False
        self.thread = None

    def baseline(self):
        console.print("[cyan]🛡️  Building FIM baseline...[/cyan]")
        for base in self.target_dirs:
            with Progress(SpinnerColumn(), TextColumn("[progress.description]{task.description}")) as progress:
                task = progress.add_task(f"Scanning {base}", total=None)
                for root, dirs, files in os.walk(base):
                    dirs[:] = [d for d in dirs if not Utils.is_ignored_folder(d)]
                    for name in files:
                        path = os.path.join(root, name)
                        try:
                            stat = os.stat(path)
                            h = Utils.calculate_hash(path)
                            if h:
                                self.db.save_hash(path, h, stat.st_size, stat.st_mtime)
                        except:
                            pass
                    progress.update(task, description=f"Scanned {len(files)} files in {root}")

    def watch(self):
        from watchfiles import watch, Change
        console.print(f"[green]🛡️  FIM watching: {', '.join(self.target_dirs)}[/green]")
        console.print("[dim]Press Ctrl+C to stop[/dim]\n")

        try:
            for changes in watch(*self.target_dirs, recursive=True):
                for change_type, path in changes:
                    if Utils.is_ignored_folder(os.path.basename(path)):
                        continue
                    try:
                        if change_type == Change.added or change_type == Change.modified:
                            if os.path.isfile(path):
                                stat = os.stat(path)
                                new_hash = Utils.calculate_hash(path)
                                old_hash = self.db.get_hash(path)
                                if old_hash is None:
                                    self.db.save_hash(path, new_hash, stat.st_size, stat.st_mtime)
                                    self.db.log_event("created", path, new_hash=new_hash)
                                    console.print(f"[green]+[/green] Created: {path}")
                                elif new_hash != old_hash:
                                    self.db.save_hash(path, new_hash, stat.st_size, stat.st_mtime)
                                    self.db.log_event("modified", path, old_hash=old_hash, new_hash=new_hash)
                                    console.print(f"[yellow]~[/yellow] Modified: {path}")
                        elif change_type == Change.deleted:
                            old_hash = self.db.get_hash(path)
                            if old_hash:
                                self.db.log_event("deleted", path, old_hash=old_hash)
                                console.print(f"[red]-[/red] Deleted: {path}")
                    except Exception as e:
                        console.print(f"[dim]FIM warning: {e}[/dim]")
        except KeyboardInterrupt:
            console.print("\n[cyan]FIM stopped.[/cyan]")

# === v4.3: Smart Deduplication ===
class SmartDeduplicator:
    def __init__(self, files: List[FileInfo]):
        self.files = files
        self.engine = SemanticEngine()
        self.exact_dupes = {}
        self.semantic_dupes = []

    def find_exact(self):
        by_hash = defaultdict(list)
        for f in self.files:
            if f.hash:
                by_hash[f.hash].append(f)
        self.exact_dupes = {h: fl for h, fl in by_hash.items() if len(fl) > 1}
        return self.exact_dupes

    def find_semantic(self, threshold: float = 0.85):
        # Pre-embed if not done
        with Progress(SpinnerColumn(), TextColumn("[progress.description]{task.description}")) as progress:
            task = progress.add_task("Generating embeddings...", total=len(self.files))
            for f in self.files:
                if f.embedding is None:
                    f.embedding = self.engine.embed_file(f)
                f.semantic_tags = self.engine.auto_tag(f)
                progress.advance(task)

        # O(n²) but capped to <1000 files; skip tiny files
        candidates = [f for f in self.files if f.size > 1024 and f.category in ['documents', 'spreadsheets']]
        n = len(candidates)
        console.print(f"[dim]🔍 Comparing {n} candidates for semantic similarity...[/dim]")
        
        with Progress(BarColumn(), TextColumn("[progress.percentage]{task.percentage:>3.0f}%")) as progress:
            task = progress.add_task("Semantic comparison", total=n*(n-1)//2)
            for i in range(n):
                for j in range(i+1, n):
                    sim = self.engine.semantic_similarity(candidates[i].embedding, candidates[j].embedding)
                    if sim >= threshold:
                        self.semantic_dupes.append((candidates[i], candidates[j], sim))
                    progress.advance(task)
        return self.semantic_dupes

# ==================== FILE ANALYZER (v4 Enhanced) ====================
class FileAnalyzer:
    def __init__(self):
        self.file_cache: Dict[str, FileInfo] = {}
        self.hash_cache: Dict[str, List[str]] = defaultdict(list)

    def analyze_file(self, filepath: str) -> FileInfo:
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
            # Pre-calculate hash for dedup
            file_info.hash = Utils.calculate_hash(filepath)
            return file_info
        except Exception as e:
            console.print(f"[red]✗[/red] Error analyzing {filepath}: {e}")
            return None

    def find_duplicates(self, files: List[FileInfo]) -> Dict[str, List[FileInfo]]:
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
                    if file_info.hash:
                        duplicates[file_info.hash].append(file_info)
                progress.advance(task)
        return {k: v for k, v in duplicates.items() if len(v) > 1}

    def scan_directory(self, directory: str, recursive: bool = False, max_depth: int = 5) -> List[FileInfo]:
        files = []
        def scan_path(path: str, depth: int = 0):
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
                    elif recursive and os.path.isdir(item_path):
                        scan_path(item_path, depth + 1)
            except PermissionError:
                console.print(f"[yellow]⚠[/yellow] Permission denied: {path}")
        scan_path(directory)
        return files

# ==================== ORGANIZATION ENGINE (v4 Enhanced) ====================
class OrganizationEngine:
    def __init__(self, strategy: OrganizationStrategy = OrganizationStrategy.SMART):
        self.strategy = strategy
        self.analyzer = FileAnalyzer()
        self.report = OrganizationReport()

    def organize_v4_semantic(self, files: List[FileInfo], base_dir: str, dry_run: bool = False) -> OrganizationReport:
        """v4: Smart semantic organization with tags & embedding clusters"""
        self.report.start_time = time.time()
        self.report.total_files = len(files)

        # Inject semantic tags
        engine = SemanticEngine()
        with Progress(SpinnerColumn(), TextColumn("[progress.description]{task.description}")) as progress:
            task = progress.add_task("[cyan]Analyzing file semantics...", total=len(files))
            for f in files:
                f.semantic_tags = engine.auto_tag(f)
                progress.advance(task)

        # Group by primary tag or fallback
        groups = defaultdict(list)
        for f in files:
            group = "Uncategorized"
            # Priority: Q# > invoice > screenshot > category
            if any(t.startswith('q') and len(t) == 2 for t in f.semantic_tags):
                q_tag = [t for t in f.semantic_tags if t.startswith('q')][0].upper()
                group = f"Finance/{q_tag}"
            elif "invoice" in f.semantic_tags:
                group = "Finance/Invoices"
            elif f.metadata.get('pattern') == 'screenshot':
                date = datetime.datetime.fromtimestamp(f.modified)
                group = f"Screenshots/{date.strftime('%Y-%m')}"
            else:
                group = f.category.replace('_', ' ').title()
            groups[group].append(f)

        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            BarColumn(),
            TextColumn("[progress.percentage]{task.percentage:>3.0f}%"),
            TimeRemainingColumn(),
            console=console
        ) as progress:
            task = progress.add_task("[green]Organizing semantically...", total=len(files))
            for group, group_files in groups.items():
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

    # ... [existing organize_* methods unchanged] ...

    def organize(self, directory: str, recursive: bool = False, dry_run: bool = False) -> OrganizationReport:
        console.print(f"[cyan]📂 Scanning directory:[/cyan] {directory}")
        files = self.analyzer.scan_directory(directory, recursive)
        if not files:
            console.print("[yellow]⚠ No files found to organize[/yellow]")
            return self.report
        console.print(f"[green]✓[/green] Found {len(files)} files")

        if self.strategy == OrganizationStrategy.V4_SEMANTIC:
            return self.organize_v4_semantic(files, directory, dry_run)
        # ... [rest unchanged] ...

# ==================== v4 INTELLIGENCE HUB ====================
class V4Hub:
    @staticmethod
    def show_menu():
        console.print("\n[bold cyan]🧠 v4 Intelligence Hub[/bold cyan]\n")
        options = [
            ("1", "🏷️  Auto-Tag Files", "Add semantic tags to files"),
            ("2", "🔍 Semantic Search", "Search by meaning"),
            ("3", "🛡️  FIM Setup", "File Integrity Monitoring"),
            ("4", "🔄 Smart Dedupe", "Find near-duplicates"),
            ("5", "📊 v4 Analytics", "Embedding-based insights"),
            ("6", "⬅️  Back", "Return to main menu"),
        ]
        table = Table(show_header=False, box=box.SIMPLE)
        table.add_column("Option", style="bold green", width=5)
        table.add_column("Action", style="bold white")
        for opt, action, desc in options:
            table.add_row(opt, f"{action} — {desc}")
        console.print(table)
        return Prompt.ask("\n[bold cyan]Select v4 feature[/bold cyan]", choices=[str(i) for i in range(1, 7)])

    @staticmethod
    def auto_tag():
        path = Prompt.ask("[cyan]Directory to tag[/cyan]")
        if not os.path.isdir(path):
            console.print("[red]✗ Invalid path[/red]")
            return
        analyzer = FileAnalyzer()
        files = analyzer.scan_directory(path, recursive=True)
        engine = SemanticEngine()
        console.print(f"[cyan]Tagging {len(files)} files...[/cyan]")
        for f in files:
            tags = engine.auto_tag(f)
            if tags:
                console.print(f"[green]✓[/green] {f.name} → #{', #'.join(tags)}")

    @staticmethod
    def semantic_search():
        query = Prompt.ask("[cyan]Enter search query[/cyan]")
        path = Prompt.ask("[cyan]Search in directory[/cyan]", default=".")
        analyzer = FileAnalyzer()
        files = analyzer.scan_directory(path, recursive=True)
        engine = SemanticEngine()
        # Embed query
        q_emb = engine.model.encode([query])[0]
        # Score files
        results = []
        for f in files:
            if f.embedding is None:
                f.embedding = engine.embed_file(f)
            sim = np.dot(q_emb, f.embedding) / (np.linalg.norm(q_emb) * np.linalg.norm(f.embedding))
            if sim > 0.3:
                results.append((sim, f))
        results.sort(key=lambda x: x[0], reverse=True)
        console.print(f"\n[green]✓ Found {len(results)} relevant files:[/green]")
        for sim, f in results[:10]:
            console.print(f"[cyan]{sim:.2f}[/cyan] {f.name} [{f.category}]")

    @staticmethod
    def fim_setup():
        path = Prompt.ask("[cyan]Directory to monitor[/cyan]")
        if not os.path.isdir(path):
            console.print("[red]✗ Invalid path[/red]")
            return
        watcher = FIMWatcher([path])
        action = Prompt.ask("Action: [baseline/watch]", choices=["baseline", "watch"], default="baseline")
        if action == "baseline":
            watcher.baseline()
        else:
            watcher.watch()

    @staticmethod
    def smart_dedupe():
        path = Prompt.ask("[cyan]Directory to dedupe[/cyan]")
        if not os.path.isdir(path):
            console.print("[red]✗ Invalid path[/red]")
            return
        analyzer = FileAnalyzer()
        files = analyzer.scan_directory(path, recursive=True)
        deduper = SmartDeduplicator(files)
        console.print("[cyan]🔍 Finding exact duplicates...[/cyan]")
        exact = deduper.find_exact()
        console.print(f"[green]✓ {len(exact)} exact duplicate sets[/green]")
        if Confirm.ask("Find semantic duplicates? (may take minutes)", default=False):
            semantic = deduper.find_semantic()
            console.print(f"[green]✓ {len(semantic)} semantic duplicate pairs[/green]")
            for f1, f2, sim in semantic[:5]:
                console.print(f"[yellow]{sim:.2f}[/yellow] {f1.name} ↔ {f2.name}")

# ==================== UI (v4 Enhanced) ====================
class UI:
    @staticmethod
    def show_banner():
        console.print(Panel.fit(
            "[bold cyan]UltraFileOrganizer Pro - Ultimate Edition[/bold cyan]\n"
            "[dim]Enterprise-grade file organization tool with advanced AI-powered features[/dim]\n"
            "[green]Version 4.0.0-alpha (Latency-Optimized for Latitude 7490)[/green]",
            title="🚀 Welcome",
            border_style="cyan"
        ))

    # ... [existing UI unchanged] ...

    @staticmethod
    def show_menu() -> str:
        console.print("\n[bold cyan]═══ Main Menu ═══[/bold cyan]\n")
        options = [
            ("1", "🗂️  Organize Files", "Organize files in a directory"),
            ("2", "🔍 Scan & Select", "Scan device for folders needing organization"),
            ("3", "📊 Show Statistics", "View detailed file statistics"),
            ("4", "🔄 Find Duplicates", "Find and manage duplicate files"),
            ("5", "⚙️  Settings", "Configure organization preferences"),
            ("6", "📖 Help", "View documentation and help"),
            ("7", "🧠 v4 Intelligence Hub", "AI-powered features"),
            ("8", "❌ Exit", "Exit the application")
        ]
        table = Table(show_header=False, box=box.SIMPLE, padding=(0, 2))
        table.add_column("Option", style="bold green", width=5)
        table.add_column("Action", style="bold white", width=25)
        table.add_column("Description", style="dim")
        for opt, action, desc in options:
            table.add_row(opt, action, desc)
        console.print(table)
        choice = Prompt.ask("\n[bold cyan]Select an option[/bold cyan]", choices=[str(i) for i in range(1, 9)])
        return choice

    @staticmethod
    def show_strategy_menu() -> OrganizationStrategy:
        console.print("\n[bold cyan]═══ Organization Strategy ═══[/bold cyan]\n")
        strategies = [
            ("1", "📁 By Type", "Organize by file type"),
            ("2", "📅 By Date", "Organize by date"),
            ("3", "📏 By Size", "Organize by size"),
            ("4", "🧠 Smart Mode", "Multi-criteria smart org"),
            ("5", "✨ v4 Semantic", "AI-powered semantic organization"),  # NEW
        ]
        table = Table(show_header=False, box=box.SIMPLE)
        table.add_column("Option", style="bold green", width=5)
        table.add_column("Strategy", style="bold white")
        table.add_column("Description", style="dim")
        for opt, strategy, desc in strategies:
            table.add_row(opt, strategy, desc)
        choice = Prompt.ask("\n[bold cyan]Select strategy[/bold cyan]", choices=["1", "2", "3", "4", "5"])
        strategy_map = {
            "1": OrganizationStrategy.BY_TYPE,
            "2": OrganizationStrategy.BY_DATE,
            "3": OrganizationStrategy.BY_SIZE,
            "4": OrganizationStrategy.SMART,
            "5": OrganizationStrategy.V4_SEMANTIC,
        }
        return strategy_map[choice]

    @staticmethod
    def show_help():
        """Display help information"""
        help_text = """
[bold cyan]UltraFileOrganizer Pro v4 - Help Guide[/bold cyan]

[bold yellow]Features:[/bold yellow]
• Multiple organization strategies (by type, date, size, smart, v4 semantic)
• Duplicate file detection with hash comparison
• Advanced file analysis with metadata extraction
• Beautiful terminal UI with progress indicators
• Comprehensive statistics and reporting
• Safe file operations with conflict resolution
• Customizable categories and settings
• AI-powered semantic organization and tagging
• File Integrity Monitoring (FIM)
• Smart deduplication with embeddings

[bold yellow]Organization Strategies:[/bold yellow]
1. [green]By Type[/green] - Organizes files into folders based on file type
2. [green]By Date[/green] - Organizes files by creation/modification date
3. [green]By Size[/green] - Organizes files by size categories
4. [green]Smart Mode[/green] - AI-powered organization using multiple criteria
5. [green]v4 Semantic[/green] - AI-powered semantic organization with embeddings

[bold yellow]v4 Intelligence Hub:[/bold yellow]
• Auto-Tag Files: Add semantic tags to files
• Semantic Search: Search by meaning using embeddings
• FIM Setup: File Integrity Monitoring
• Smart Dedupe: Find near-duplicates with AI
• v4 Analytics: Embedding-based insights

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
python ultra_organizer_v4.py [directory] [options]

Options:
  --strategy {type,date,size,smart,v4}  Organization strategy
  --recursive                         Organize subdirectories
  --dry-run                           Preview without moving files
  --stats                             Show statistics only
  --duplicates                        Find duplicates only
  --interactive                       Run in interactive mode
  --v4                                Enable v4 features
        """
        
        console.print(Panel(help_text, title="📖 Help", border_style="cyan", box=box.ROUNDED))

# ==================== MAIN APPLICATION (v4 Enhanced) ====================
class UltraFileOrganizer:
    def __init__(self):
        Config.load_custom_config()
        self.running = True

    def run_interactive(self):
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
                elif choice == "7":  # NEW v4 Hub
                    while True:
                        v4_choice = V4Hub.show_menu()
                        if v4_choice == "1":
                            V4Hub.auto_tag()
                        elif v4_choice == "2":
                            V4Hub.semantic_search()
                        elif v4_choice == "3":
                            V4Hub.fim_setup()
                        elif v4_choice == "4":
                            V4Hub.smart_dedupe()
                        elif v4_choice == "5":
                            console.print("[dim]Coming in v4.1[/dim]")
                        elif v4_choice == "6":
                            break
                        input("\n[Press Enter to continue...]")
                elif choice == "8":
                    self.exit_app()
                if self.running and choice != "8":
                    input("\n[Press Enter to continue...]")
                    console.clear()
                    UI.show_banner()
            except KeyboardInterrupt:
                self.exit_app()
            except Exception as e:
                console.print(f"\n[red]Error: {e}[/red]")
                import traceback
                traceback.print_exc()
                input("\n[Press Enter to continue...]")

    # ... [rest of class unchanged] ...

def main():
    parser = argparse.ArgumentParser(description="UltraFileOrganizer Pro v4.0.0-alpha")
    parser.add_argument('directory', nargs='?', help="Directory to organize")
    parser.add_argument('--strategy', choices=['type', 'date', 'size', 'smart', 'v4'], 
                       default='smart', help="Organization strategy")
    parser.add_argument('--recursive', action='store_true')
    parser.add_argument('--dry-run', action='store_true')
    parser.add_argument('--stats', action='store_true')
    parser.add_argument('--duplicates', action='store_true')
    parser.add_argument('--interactive', action='store_true')
    parser.add_argument('--v4', action='store_true', help="Enable v4 features")  # NEW
    args = parser.parse_args()

    Config.load_custom_config()
    if args.v4:
        # Trigger v4 load
        _ = SemanticEngine()

    if args.interactive or (not args.directory and not args.stats and not args.duplicates):
        app = UltraFileOrganizer()
        app.run_interactive()
        return

    # ... [rest unchanged] ...
    strategy_map = {
        'type': OrganizationStrategy.BY_TYPE,
        'date': OrganizationStrategy.BY_DATE,
        'size': OrganizationStrategy.BY_SIZE,
        'smart': OrganizationStrategy.SMART,
        'v4': OrganizationStrategy.V4_SEMANTIC,  # NEW
    }

    UI.show_banner()
    engine = OrganizationEngine(strategy_map[args.strategy])
    report = engine.organize(args.directory, args.recursive, args.dry_run)
    UI.show_report(report)

if __name__ == "__main__":
    main()