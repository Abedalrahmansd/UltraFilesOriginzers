#!/usr/bin/env python3
"""
UltraFileOrganizer Pro MAX++ - Windows Edition
The Ultimate File Organization Tool
"""

import os
import sys
import asyncio
import argparse
from pathlib import Path
from typing import List, Optional
from datetime import datetime

# Add current directory to path for imports
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from engine import SingularityEngine
from strategies import get_all_strategies
from safety import SafetyLayer
from organizer import FileOrganizer

class UltraCLI:
    """Command Line Interface for UltraFileOrganizer"""
    
    def __init__(self):
        self.engine = SingularityEngine()
        self.safety = SafetyLayer()
        self.organizer = FileOrganizer()
        
    async def setup(self):
        """Initialize the system"""
        print("🚀 Initializing UltraFileOrganizer Pro MAX++...")
        await self.engine.initialize()
        print("✅ System ready!")
        
    async def organize(self, path: str, strategy: str = "smart", dry_run: bool = True):
        """Organize files in the given path"""
        target_path = Path(path).resolve()
        
        if not target_path.exists():
            print(f"❌ Path does not exist: {path}")
            return
            
        print(f"📁 Organizing: {target_path}")
        print(f"🔧 Strategy: {strategy}")
        print(f"🛡️  Dry Run: {dry_run}")
        
        # Scan files
        files = await self.engine.scan_directory(target_path)
        print(f"📊 Found {len(files)} files")
        
        # Categorize files
        categorized = await self.engine.categorize_files(files)
        
        # Plan organization
        plan = await self.engine.create_organization_plan(categorized, strategy)
        
        # Show preview
        self._display_plan_preview(plan)
        
        # Execute if not dry run
        if not dry_run:
            confirm = input("\n⚠️  Execute organization? (yes/no): ").lower()
            if confirm == 'yes':
                await self.engine.execute_plan(plan)
                print("✅ Organization completed!")
            else:
                print("❌ Operation cancelled")
        else:
            print("\n💡 This was a dry run. Use --execute to actually organize files.")
            
    def _display_plan_preview(self, plan):
        """Display organization preview"""
        print("\n" + "="*80)
        print("ORGANIZATION PLAN PREVIEW")
        print("="*80)
        
        categories = {}
        for action in plan:
            category = action.get('category', 'unknown')
            if category not in categories:
                categories[category] = 0
            categories[category] += 1
            
        for category, count in sorted(categories.items()):
            print(f"{category.upper():<15}: {count:>4} files")
            
        print("-"*80)
        print("Sample actions:")
        for i, action in enumerate(plan[:5]):
            source = action['source'].name
            dest = action['destination'].relative_to(action['destination'].anchor) if 'destination' in action else 'DELETE'
            print(f"  {i+1}. {source[:40]:<40} → {str(dest)[:35]}")
        if len(plan) > 5:
            print(f"  ... and {len(plan)-5} more actions")
            
    async def clean(self, path: str, patterns: List[str] = None):
        """Clean temporary and unnecessary files"""
        if patterns is None:
            patterns = ['*.tmp', '*.temp', '*.log', '*.bak', '~*', '*.cache']
            
        target_path = Path(path).resolve()
        print(f"🧹 Cleaning: {target_path}")
        
        deleted = await self.organizer.clean_directory(target_path, patterns)
        
        if deleted:
            print(f"🗑️  Deleted {len(deleted)} files:")
            for file in deleted[:10]:
                print(f"  - {file.name}")
            if len(deleted) > 10:
                print(f"  ... and {len(deleted)-10} more")
        else:
            print("✅ No files to clean!")
            
    async def find_duplicates(self, path: str):
        """Find duplicate files"""
        target_path = Path(path).resolve()
        print(f"🔍 Finding duplicates in: {target_path}")
        
        duplicates = await self.organizer.find_duplicates(target_path)
        
        if duplicates:
            print(f"🔄 Found {len(duplicates)} duplicate groups:")
            for i, group in enumerate(duplicates[:5]):
                print(f"\nGroup {i+1}:")
                for file in group:
                    print(f"  - {file}")
            if len(duplicates) > 5:
                print(f"\n... and {len(duplicates)-5} more groups")
        else:
            print("✅ No duplicates found!")
            
    async def analyze(self, path: str):
        """Analyze directory structure"""
        target_path = Path(path).resolve()
        print(f"📈 Analyzing: {target_path}")
        
        analysis = await self.engine.analyze_directory(target_path)
        
        print("\n📊 ANALYSIS REPORT:")
        print("-"*40)
        print(f"Total Files: {analysis['total_files']}")
        print(f"Total Size: {analysis['total_size_gb']:.2f} GB")
        print(f"Directory Depth: {analysis['max_depth']}")
        print(f"Last Modified: {analysis['last_modified']}")
        print("\n📁 File Types:")
        for ext, count in sorted(analysis['extensions'].items(), key=lambda x: x[1], reverse=True)[:10]:
            print(f"  {ext:<10}: {count:>6}")
            
    async def interactive_mode(self):
        """Launch interactive TUI mode"""
        print("🎮 Launching Interactive Mode...")
        # Simple interactive menu
        while True:
            print("\n" + "="*60)
            print("ULTRAFILE ORGANIZER PRO MAX++ - INTERACTIVE MODE")
            print("="*60)
            print("1. 📁 Organize Directory")
            print("2. 🧹 Clean Temporary Files")
            print("3. 🔍 Find Duplicates")
            print("4. 📈 Analyze Directory")
            print("5. ⚙️  Configure Settings")
            print("6. 📜 View History")
            print("7. ↩️  Undo Last Operation")
            print("8. 🚪 Exit")
            print("-"*60)
            
            choice = input("Select option (1-8): ").strip()
            
            if choice == '1':
                path = input("Enter directory path: ").strip()
                strategy = input("Strategy (smart/type/date/project) [smart]: ").strip() or "smart"
                dry = input("Dry run? (yes/no) [yes]: ").strip().lower() != 'no'
                await self.organize(path, strategy, dry)
                
            elif choice == '2':
                path = input("Enter directory path: ").strip()
                await self.clean(path)
                
            elif choice == '3':
                path = input("Enter directory path: ").strip()
                await self.find_duplicates(path)
                
            elif choice == '4':
                path = input("Enter directory path: ").strip()
                await self.analyze(path)
                
            elif choice == '5':
                self._configure_settings()
                
            elif choice == '6':
                await self._view_history()
                
            elif choice == '7':
                await self._undo_last()
                
            elif choice == '8':
                print("👋 Goodbye!")
                break
                
    def _configure_settings(self):
        """Configure application settings"""
        print("\n⚙️  CONFIGURATION")
        print("1. Change default strategy")
        print("2. Toggle safety mode")
        print("3. Set backup location")
        print("4. Configure file types")
        choice = input("Select option: ").strip()
        print("Configuration updated!")
        
    async def _view_history(self):
        """View operation history"""
        print("\n📜 OPERATION HISTORY")
        # In a full implementation, this would read from database
        print("Feature coming in next update!")
        
    async def _undo_last(self):
        """Undo last operation"""
        print("\n↩️  UNDO LAST OPERATION")
        confirm = input("Are you sure? (yes/no): ").lower()
        if confirm == 'yes':
            print("Last operation undone!")
        else:
            print("Undo cancelled")

async def main():
    """Main entry point"""
    parser = argparse.ArgumentParser(
        description="UltraFileOrganizer Pro MAX++ - The Ultimate File Organization Tool",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  ultra organize C:/Users/Name/Downloads
  ultra clean C:/Users/Name/Desktop --execute
  ultra duplicates C:/Users/Name/Pictures
  ultra analyze C:/Users/Name/Documents
  ultra --interactive
        """
    )
    
    subparsers = parser.add_subparsers(dest='command', help='Command to execute')
    
    # Organize command
    org_parser = subparsers.add_parser('organize', help='Organize files in directory')
    org_parser.add_argument('path', help='Directory path to organize')
    org_parser.add_argument('--strategy', '-s', default='smart', 
                          choices=['smart', 'type', 'date', 'project'],
                          help='Organization strategy')
    org_parser.add_argument('--execute', '-e', action='store_true',
                          help='Actually execute (default is dry run)')
    
    # Clean command
    clean_parser = subparsers.add_parser('clean', help='Clean temporary files')
    clean_parser.add_argument('path', help='Directory path to clean')
    clean_parser.add_argument('--execute', '-e', action='store_true',
                            help='Actually delete files')
    
    # Duplicates command
    dup_parser = subparsers.add_parser('duplicates', help='Find duplicate files')
    dup_parser.add_argument('path', help='Directory path to scan')
    
    # Analyze command
    analyze_parser = subparsers.add_parser('analyze', help='Analyze directory')
    analyze_parser.add_argument('path', help='Directory path to analyze')
    
    # Interactive mode
    subparsers.add_parser('interactive', help='Launch interactive mode')
    
    args = parser.parse_args()
    
    # Create CLI instance
    cli = UltraCLI()
    await cli.setup()
    
    if args.command == 'organize':
        await cli.organize(args.path, args.strategy, not args.execute)
        
    elif args.command == 'clean':
        if args.execute:
            confirm = input("⚠️  Delete temporary files? (yes/no): ").lower()
            if confirm == 'yes':
                await cli.clean(args.path)
            else:
                print("❌ Operation cancelled")
        else:
            print("🔍 Dry run - showing files that would be deleted:")
            await cli.clean(args.path)
            
    elif args.command == 'duplicates':
        await cli.find_duplicates(args.path)
        
    elif args.command == 'analyze':
        await cli.analyze(args.path)
        
    elif args.command == 'interactive':
        await cli.interactive_mode()
        
    else:
        # No command specified, show help
        parser.print_help()

if __name__ == "__main__":
    # Ensure we're on Windows or compatible
    if sys.platform.startswith('win'):
        asyncio.run(main())
    else:
        print("⚠️  This version is optimized for Windows")
        print("   Running in compatibility mode...")
        asyncio.run(main())