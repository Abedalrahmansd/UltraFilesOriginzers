"""
Core engine for UltraFileOrganizer Pro MAX++
"""

import asyncio
import hashlib
import mimetypes
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Any, Optional
import json
import aiofiles
import aiofiles.os

class SingularityEngine:
    """Main orchestration engine"""
    
    def __init__(self):
        self.strategies = {}
        self.history = []
        self.config = {}
        
    async def initialize(self):
        """Initialize the engine"""
        print("🔧 Initializing engine...")
        # Load configuration
        await self._load_config()
        # Initialize strategies
        await self._init_strategies()
        
    async def _load_config(self):
        """Load configuration from file"""
        config_path = Path.home() / '.ultra' / 'config.json'
        if config_path.exists():
            async with aiofiles.open(config_path, 'r') as f:
                self.config = json.loads(await f.read())
        else:
            self.config = {
                'safety_mode': True,
                'backup_enabled': True,
                'default_strategy': 'smart',
                'protected_paths': [],
                'file_type_categories': self._get_default_categories()
            }
            await self._save_config()
            
    async def _save_config(self):
        """Save configuration to file"""
        config_dir = Path.home() / '.ultra'
        config_dir.mkdir(exist_ok=True)
        
        config_path = config_dir / 'config.json'
        async with aiofiles.open(config_path, 'w') as f:
            await f.write(json.dumps(self.config, indent=2))
            
    def _get_default_categories(self):
        """Get default file type categories"""
        return {
            'images': ['.jpg', '.jpeg', '.png', '.gif', '.bmp', '.tiff', '.webp', '.svg'],
            'documents': ['.pdf', '.doc', '.docx', '.txt', '.rtf', '.odt', '.xls', '.xlsx', '.ppt', '.pptx'],
            'media': ['.mp3', '.mp4', '.avi', '.mkv', '.mov', '.wav', '.flac', '.m4a'],
            'archives': ['.zip', '.rar', '.7z', '.tar', '.gz', '.bz2'],
            'code': ['.py', '.js', '.html', '.css', '.java', '.cpp', '.c', '.php', '.json', '.xml'],
            'executables': ['.exe', '.msi', '.bat', '.sh', '.app'],
            'data': ['.csv', '.db', '.sqlite', '.jsonl', '.parquet'],
        }
        
    async def _init_strategies(self):
        """Initialize organization strategies"""
        from strategies import get_all_strategies
        self.strategies = get_all_strategies()
        
    async def scan_directory(self, path: Path, recursive: bool = True) -> List[Dict]:
        """Scan directory and return file information"""
        files = []
        
        if recursive:
            iterator = path.rglob('*')
        else:
            iterator = path.glob('*')
            
        for file_path in iterator:
            if file_path.is_file():
                try:
                    stat = file_path.stat()
                    mime_type, _ = mimetypes.guess_type(file_path)
                    
                    file_info = {
                        'path': file_path,
                        'name': file_path.name,
                        'size': stat.st_size,
                        'modified': datetime.fromtimestamp(stat.st_mtime),
                        'created': datetime.fromtimestamp(stat.st_ctime),
                        'extension': file_path.suffix.lower(),
                        'mime_type': mime_type or 'unknown',
                        'category': self._categorize_file(file_path),
                        'hash': await self._calculate_hash(file_path)
                    }
                    files.append(file_info)
                except (OSError, PermissionError):
                    continue
                    
        return files
        
    async def _calculate_hash(self, file_path: Path, chunk_size: int = 8192) -> str:
        """Calculate file hash"""
        hasher = hashlib.blake2b()
        try:
            async with aiofiles.open(file_path, 'rb') as f:
                while chunk := await f.read(chunk_size):
                    hasher.update(chunk)
            return hasher.hexdigest()
        except:
            return ''
            
    def _categorize_file(self, file_path: Path) -> str:
        """Categorize file by extension"""
        ext = file_path.suffix.lower()
        
        for category, extensions in self.config.get('file_type_categories', {}).items():
            if ext in extensions:
                return category
                
        return 'other'
        
    async def categorize_files(self, files: List[Dict]) -> Dict[str, List[Dict]]:
        """Categorize files into groups"""
        categorized = {}
        for file in files:
            category = file.get('category', 'other')
            if category not in categorized:
                categorized[category] = []
            categorized[category].append(file)
        return categorized
        
    async def create_organization_plan(self, categorized: Dict, strategy: str = 'smart') -> List[Dict]:
        """Create organization plan based on strategy"""
        strategy_func = self.strategies.get(strategy, self.strategies['smart'])
        return await strategy_func(categorized)
        
    async def execute_plan(self, plan: List[Dict]) -> Dict:
        """Execute organization plan"""
        results = {
            'success': 0,
            'failed': 0,
            'errors': []
        }
        
        for action in plan:
            try:
                if action['action'] == 'move':
                    await self._move_file(action['source'], action['destination'])
                elif action['action'] == 'copy':
                    await self._copy_file(action['source'], action['destination'])
                elif action['action'] == 'delete':
                    if self.config.get('safety_mode', True):
                        print(f"⚠️  Skipping delete in safety mode: {action['source']}")
                        continue
                    await self._delete_file(action['source'])
                    
                results['success'] += 1
                self.history.append(action)
                
            except Exception as e:
                results['failed'] += 1
                results['errors'].append(str(e))
                
        # Save history
        await self._save_history()
        
        return results
        
    async def _move_file(self, source: Path, destination: Path):
        """Move file with safety checks"""
        # Create destination directory if it doesn't exist
        destination.parent.mkdir(parents=True, exist_ok=True)
        
        # Check if destination exists
        if destination.exists():
            # Add timestamp to avoid overwriting
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            new_name = f"{destination.stem}_{timestamp}{destination.suffix}"
            destination = destination.with_name(new_name)
            
        await aiofiles.os.rename(str(source), str(destination))
        
    async def _copy_file(self, source: Path, destination: Path):
        """Copy file"""
        destination.parent.mkdir(parents=True, exist_ok=True)
        
        async with aiofiles.open(source, 'rb') as src:
            async with aiofiles.open(destination, 'wb') as dst:
                while chunk := await src.read(8192):
                    await dst.write(chunk)
                    
    async def _delete_file(self, path: Path):
        """Delete file"""
        path.unlink()
        
    async def analyze_directory(self, path: Path) -> Dict[str, Any]:
        """Analyze directory structure"""
        files = await self.scan_directory(path, recursive=True)
        
        if not files:
            return {
                'total_files': 0,
                'total_size_gb': 0,
                'max_depth': 0,
                'last_modified': None,
                'extensions': {}
            }
            
        total_size = sum(f['size'] for f in files)
        extensions = {}
        
        for file in files:
            ext = file['extension']
            extensions[ext] = extensions.get(ext, 0) + 1
            
        last_modified = max(f['modified'] for f in files)
        
        # Calculate max depth
        max_depth = 0
        for file in files:
            depth = len(file['path'].relative_to(path).parts)
            max_depth = max(max_depth, depth)
            
        return {
            'total_files': len(files),
            'total_size_gb': total_size / (1024**3),
            'max_depth': max_depth,
            'last_modified': last_modified.strftime("%Y-%m-%d %H:%M:%S"),
            'extensions': extensions
        }
        
    async def _save_history(self):
        """Save operation history"""
        history_path = Path.home() / '.ultra' / 'history.json'
        async with aiofiles.open(history_path, 'w') as f:
            await f.write(json.dumps(self.history[-100:], indent=2, default=str))