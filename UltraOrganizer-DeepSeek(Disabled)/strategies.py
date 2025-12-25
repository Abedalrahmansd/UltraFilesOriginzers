"""
Organization strategies for UltraFileOrganizer
"""

import asyncio
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Any
import re

async def smart_strategy(categorized_files: Dict) -> List[Dict]:
    """Smart organization strategy - combines type and date"""
    actions = []
    
    for category, files in categorized_files.items():
        for file in files:
            source_path = file['path']
            
            # Create destination based on category and date
            date_part = file['modified'].strftime("%Y/%m")
            
            if category == 'images':
                # Further categorize images by content type
                if 'screenshot' in source_path.name.lower():
                    dest_folder = f"Pictures/Screenshots/{date_part}"
                elif 'wallpaper' in source_path.name.lower():
                    dest_folder = f"Pictures/Wallpapers/{date_part}"
                else:
                    dest_folder = f"Pictures/{date_part}"
                    
            elif category == 'documents':
                # Categorize documents by type
                if file['extension'] in ['.pdf']:
                    dest_folder = f"Documents/PDFs/{date_part}"
                elif file['extension'] in ['.doc', '.docx']:
                    dest_folder = f"Documents/Word/{date_part}"
                elif file['extension'] in ['.xls', '.xlsx']:
                    dest_folder = f"Documents/Excel/{date_part}"
                else:
                    dest_folder = f"Documents/{date_part}"
                    
            elif category == 'media':
                if file['extension'] in ['.mp3', '.wav', '.flac']:
                    dest_folder = f"Music/{date_part}"
                else:
                    dest_folder = f"Videos/{date_part}"
                    
            elif category == 'code':
                dest_folder = f"Code/{file['extension'][1:].upper()}"
                
            else:
                dest_folder = f"Files/{category}/{date_part}"
                
            dest_path = Path.home() / dest_folder / source_path.name
            
            actions.append({
                'source': source_path,
                'destination': dest_path,
                'action': 'move',
                'category': category,
                'reason': f'Smart organization by type and date'
            })
            
    return actions

async def type_strategy(categorized_files: Dict) -> List[Dict]:
    """Organize by file type only"""
    actions = []
    
    for category, files in categorized_files.items():
        for file in files:
            source_path = file['path']
            dest_path = Path.home() / "Organized" / category / source_path.name
            
            actions.append({
                'source': source_path,
                'destination': dest_path,
                'action': 'move',
                'category': category,
                'reason': f'Type-based organization'
            })
            
    return actions

async def date_strategy(categorized_files: Dict) -> List[Dict]:
    """Organize by date only"""
    actions = []
    
    for category, files in categorized_files.items():
        for file in files:
            source_path = file['path']
            date_part = file['modified'].strftime("%Y/%m/%d")
            dest_path = Path.home() / "Organized" / date_part / source_path.name
            
            actions.append({
                'source': source_path,
                'destination': dest_path,
                'action': 'move',
                'category': category,
                'reason': f'Date-based organization ({date_part})'
            })
            
    return actions

async def project_strategy(categorized_files: Dict) -> List[Dict]:
    """Organize by project (detects project names from folder structure)"""
    actions = []
    
    project_patterns = [
        r'project[-_\s]?(\w+)',
        r'proj[-_\s]?(\w+)',
        r'(\w+)[-_\s]?docs?',
        r'(\w+)[-_\s]?files',
    ]
    
    for category, files in categorized_files.items():
        for file in files:
            source_path = file['path']
            
            # Try to detect project name from path
            project_name = "Misc"
            path_str = str(source_path).lower()
            
            for pattern in project_patterns:
                match = re.search(pattern, path_str)
                if match:
                    project_name = match.group(1).title()
                    break
                    
            dest_path = Path.home() / "Projects" / project_name / category / source_path.name
            
            actions.append({
                'source': source_path,
                'destination': dest_path,
                'action': 'move',
                'category': category,
                'reason': f'Project-based organization ({project_name})'
            })
            
    return actions

async def clean_strategy(categorized_files: Dict) -> List[Dict]:
    """Cleanup strategy - identifies temporary and cache files"""
    actions = []
    
    temp_patterns = [
        '*.tmp', '*.temp', '*.log', '*.bak', '~*', '*.cache',
        'thumbs.db', '.ds_store', 'desktop.ini'
    ]
    
    for category, files in categorized_files.items():
        for file in files:
            source_path = file['path']
            
            # Check if file matches temp patterns
            for pattern in temp_patterns:
                if source_path.match(pattern) or \
                   'cache' in source_path.name.lower() or \
                   'temp' in source_path.parent.name.lower():
                    
                    actions.append({
                        'source': source_path,
                        'action': 'delete',
                        'category': 'temp',
                        'reason': 'Temporary/cache file detected'
                    })
                    break
                    
    return actions

def get_all_strategies() -> Dict[str, Any]:
    """Get all available strategies"""
    return {
        'smart': smart_strategy,
        'type': type_strategy,
        'date': date_strategy,
        'project': project_strategy,
        'clean': clean_strategy,
    }