"""
Safety layer for UltraFileOrganizer
"""

import asyncio
from pathlib import Path
from typing import List, Set, Optional
import aiofiles
import aiofiles.os

class SafetyLayer:
    """Safety and security layer for file operations"""
    
    def __init__(self):
        self.protected_paths = self._get_protected_paths()
        self.backup_dir = Path.home() / '.ultra' / 'backups'
        self.backup_dir.mkdir(parents=True, exist_ok=True)
        
    def _get_protected_paths(self) -> Set[Path]:
        """Get list of protected system paths"""
        protected = set()
        
        # Windows protected paths
        if hasattr(Path, 'home'):
            # System directories
            system_dirs = [
                Path('C:/Windows'),
                Path('C:/Program Files'),
                Path('C:/Program Files (x86)'),
                Path('C:/ProgramData'),
                Path('C:/System Volume Information'),
                Path.home() / 'AppData',
                Path.home() / 'Application Data',
            ]
            
            for dir_path in system_dirs:
                if dir_path.exists():
                    protected.add(dir_path.resolve())
                    
        # Add user's important directories
        important = [
            Path.home() / 'Documents',
            Path.home() / 'Pictures',
            Path.home() / 'Music',
            Path.home() / 'Videos',
            Path.home() / 'Desktop',
        ]
        
        for dir_path in important:
            protected.add(dir_path.resolve())
            
        return protected
        
    async def is_safe_path(self, path: Path) -> bool:
        """Check if path is safe to operate on"""
        resolved = path.resolve()
        
        # Check if it's a protected path
        for protected in self.protected_paths:
            try:
                if resolved.is_relative_to(protected):
                    return False
            except ValueError:
                continue
                
        # Check if it's a system file
        system_files = {
            'ntuser.dat', 'ntuser.dat.log', 'pagefile.sys',
            'swapfile.sys', 'hiberfil.sys'
        }
        
        if resolved.name.lower() in system_files:
            return False
            
        return True
        
    async def create_backup(self, file_path: Path) -> Optional[Path]:
        """Create backup of file before operation"""
        if not await self.is_safe_path(file_path):
            return None
            
        try:
            # Create backup filename with timestamp
            timestamp = asyncio.get_event_loop().time()
            backup_name = f"{file_path.stem}_backup_{int(timestamp)}{file_path.suffix}"
            backup_path = self.backup_dir / backup_name
            
            # Copy file
            async with aiofiles.open(file_path, 'rb') as src:
                async with aiofiles.open(backup_path, 'wb') as dst:
                    while chunk := await src.read(8192):
                        await dst.write(chunk)
                        
            return backup_path
            
        except Exception:
            return None
            
    async def validate_operation(self, source: Path, destination: Path, operation: str) -> bool:
        """Validate if operation is safe"""
        # Check source safety
        if not await self.is_safe_path(source):
            return False
            
        # For move/copy operations, check destination
        if operation in ['move', 'copy']:
            # Check if destination is in protected path
            if not await self.is_safe_path(destination.parent):
                return False
                
            # Check if we're trying to overwrite important file
            if destination.exists():
                # Allow overwriting only if destination is also not protected
                if not await self.is_safe_path(destination):
                    return False
                    
        # For delete operations, extra caution
        if operation == 'delete':
            # Never delete from certain directories
            never_delete_from = [
                Path.home() / 'Documents',
                Path.home() / 'Pictures',
                Path.home() / 'Videos',
                Path.home() / 'Music',
            ]
            
            for dir_path in never_delete_from:
                try:
                    if source.is_relative_to(dir_path):
                        return False
                except ValueError:
                    continue
                    
        return True
        
    async def log_operation(self, operation: dict):
        """Log operation for safety and undo capability"""
        log_file = self.backup_dir / 'operations.log'
        
        log_entry = {
            'timestamp': asyncio.get_event_loop().time(),
            'operation': operation.get('action'),
            'source': str(operation.get('source')),
            'destination': str(operation.get('destination', '')),
            'backup': str(await self.create_backup(operation['source']) if operation.get('action') != 'delete' else ''),
            'status': 'planned'
        }
        
        async with aiofiles.open(log_file, 'a') as f:
            await f.write(str(log_entry) + '\n')