"""
File organizer module
"""

import asyncio
import hashlib
from pathlib import Path
from typing import List, Dict, Set, Tuple
import aiofiles
from collections import defaultdict

class FileOrganizer:
    """File organization utilities"""
    
    def __init__(self):
        self.chunk_size = 65536
        
    async def clean_directory(self, directory: Path, patterns: List[str] = None) -> List[Path]:
        """Clean directory of temporary files"""
        if patterns is None:
            patterns = ['*.tmp', '*.temp', '*.log', '*.bak', '~*', '*.cache']
            
        deleted = []
        
        # Use rglob to find files matching patterns
        for pattern in patterns:
            for file_path in directory.rglob(pattern):
                try:
                    # Double check it's a file (not directory)
                    if file_path.is_file():
                        # Additional safety check
                        if self._is_temp_file(file_path):
                            file_path.unlink()
                            deleted.append(file_path)
                except (OSError, PermissionError):
                    continue
                    
        return deleted
        
    def _is_temp_file(self, file_path: Path) -> bool:
        """Check if file appears to be temporary"""
        name = file_path.name.lower()
        
        # Common temp file indicators
        temp_indicators = [
            'temp', 'tmp', 'cache', 'log', 'bak',
            '~$', '._', '.swp', '.swo'
        ]
        
        for indicator in temp_indicators:
            if indicator in name:
                return True
                
        # Check file size (very small files might be temp)
        try:
            if file_path.stat().st_size < 1024:  # Less than 1KB
                return True
        except:
            pass
            
        return False
        
    async def find_duplicates(self, directory: Path) -> List[List[Path]]:
        """Find duplicate files in directory"""
        hash_groups = defaultdict(list)
        
        # First pass: group by file size (quick filter)
        size_groups = defaultdict(list)
        
        for file_path in directory.rglob('*'):
            if file_path.is_file():
                try:
                    size = file_path.stat().st_size
                    size_groups[size].append(file_path)
                except (OSError, PermissionError):
                    continue
                    
        # Second pass: calculate hash for files with same size
        for size, files in size_groups.items():
            if len(files) > 1:
                for file_path in files:
                    try:
                        file_hash = await self._calculate_file_hash(file_path)
                        hash_groups[file_hash].append(file_path)
                    except:
                        continue
                        
        # Return only groups with duplicates
        return [files for files in hash_groups.values() if len(files) > 1]
        
    async def _calculate_file_hash(self, file_path: Path) -> str:
        """Calculate hash of file"""
        hasher = hashlib.md5()  # Using MD5 for speed in duplicate detection
        
        try:
            async with aiofiles.open(file_path, 'rb') as f:
                while chunk := await f.read(self.chunk_size):
                    hasher.update(chunk)
            return hasher.hexdigest()
        except:
            return ''
            
    async def organize_by_extension(self, directory: Path, output_dir: Path = None):
        """Organize files by their extensions"""
        if output_dir is None:
            output_dir = directory / 'Organized'
            
        output_dir.mkdir(exist_ok=True)
        
        organized = defaultdict(list)
        
        for file_path in directory.rglob('*'):
            if file_path.is_file() and file_path.parent != output_dir:
                ext = file_path.suffix.lower()
                if not ext:
                    ext = 'no_extension'
                    
                # Create extension directory
                ext_dir = output_dir / ext[1:] if ext != 'no_extension' else output_dir / 'no_extension'
                ext_dir.mkdir(exist_ok=True)
                
                # Move file
                dest = ext_dir / file_path.name
                try:
                    await self._safe_move(file_path, dest)
                    organized[ext].append(file_path)
                except:
                    pass
                    
        return organized
        
    async def _safe_move(self, source: Path, destination: Path):
        """Safely move file with duplicate handling"""
        if not destination.exists():
            await self._move_file(source, destination)
        else:
            # Handle duplicate names
            counter = 1
            while True:
                new_name = f"{destination.stem}_{counter}{destination.suffix}"
                new_dest = destination.with_name(new_name)
                if not new_dest.exists():
                    await self._move_file(source, new_dest)
                    break
                counter += 1
                
    async def _move_file(self, source: Path, destination: Path):
        """Move file"""
        destination.parent.mkdir(parents=True, exist_ok=True)
        
        try:
            # Try rename first (faster, same filesystem)
            source.rename(destination)
        except:
            # Fall back to copy + delete
            async with aiofiles.open(source, 'rb') as src:
                async with aiofiles.open(destination, 'wb') as dst:
                    while chunk := await src.read(8192):
                        await dst.write(chunk)
            source.unlink()
            
    async def analyze_file_types(self, directory: Path) -> Dict:
        """Analyze file types in directory"""
        extensions = defaultdict(int)
        total_size = 0
        
        for file_path in directory.rglob('*'):
            if file_path.is_file():
                try:
                    stat = file_path.stat()
                    ext = file_path.suffix.lower()
                    extensions[ext] += 1
                    total_size += stat.st_size
                except:
                    continue
                    
        return {
            'extensions': dict(extensions),
            'total_files': sum(extensions.values()),
            'total_size_gb': total_size / (1024 ** 3),
            'unique_extensions': len(extensions)
        }