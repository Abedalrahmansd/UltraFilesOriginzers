import os
import sys
import shutil
import argparse
import logging
from collections import defaultdict, Counter
import difflib
import datetime
import json
import heapq

# ANSI color codes
class Colors:
    GREEN = '\033[92m'
    RED = '\033[91m'
    YELLOW = '\033[93m'
    BLUE = '\033[94m'
    MAGENTA = '\033[95m'
    CYAN = '\033[96m'
    RESET = '\033[0m'

# Setup logging
def setup_logging():
    logs_dir = os.path.join(os.path.dirname(__file__), 'logs')
    os.makedirs(logs_dir, exist_ok=True)
    log_file = os.path.join(logs_dir, f'SmartFileOrganizer_{datetime.datetime.now().strftime("%Y%m%d_%H%M%S")}.log')
    
    # File handler (no colors)
    file_handler = logging.FileHandler(log_file)
    file_handler.setFormatter(logging.Formatter('%(asctime)s - %(levelname)s - %(message)s'))
    
    # Console handler with colors
    console_handler = logging.StreamHandler()
    console_handler.setFormatter(ColoredFormatter('%(asctime)s - %(levelname)s - %(message)s'))
    
    logger = logging.getLogger()
    logger.setLevel(logging.INFO)
    logger.addHandler(file_handler)
    logger.addHandler(console_handler)
    
    return log_file

# Colored formatter for console
class ColoredFormatter(logging.Formatter):
    def format(self, record):
        if record.levelno == logging.INFO:
            record.msg = f"{Colors.BLUE}{record.msg}{Colors.RESET}"
        elif record.levelno == logging.WARNING:
            record.msg = f"{Colors.YELLOW}{record.msg}{Colors.RESET}"
        elif record.levelno >= logging.ERROR:
            record.msg = f"{Colors.RED}{record.msg}{Colors.RESET}"
        return super().format(record)

def load_config():
    global MIN_FILES_SCAN, SIMILARITY_THRESHOLD, MAX_SCAN_RESULTS, MAX_SEARCH_RESULTS, SCAN_DEPTH_LIMIT, LOG_LEVEL, TEST_ENV_DIRS, TEST_ENV_FILES_PER_DIR, ENABLE_COLORS, TEST_SCRIPT
    
    config_file = os.path.join(os.path.dirname(__file__), 'config.json')
    if os.path.exists(config_file):
        try:
            with open(config_file, 'r') as f:
                custom_config = json.load(f)
            CATEGORIES.update(custom_config.get('categories', {}))
            
            options = custom_config.get('options', {})
            MIN_FILES_SCAN = options.get('min_files_for_scan', 3)
            SIMILARITY_THRESHOLD = options.get('similarity_threshold', 0.6)
            MAX_SCAN_RESULTS = options.get('max_scan_results', 20)
            MAX_SEARCH_RESULTS = options.get('max_search_results', 20)
            SCAN_DEPTH_LIMIT = options.get('scan_depth_limit', 3)
            LOG_LEVEL = options.get('log_level', 'INFO')
            TEST_ENV_DIRS = options.get('test_env_dirs', 3)
            TEST_ENV_FILES_PER_DIR = options.get('test_env_files_per_dir', 15)
            ENABLE_COLORS = options.get('enable_colors', True)
            ADVANCED_DEPTH = options.get('advanced_depth', 3)
            DEFAULT_ADVANCED = options.get('default_advanced', False)
            
            test_tool = custom_config.get('test_tool', {})
            TEST_SCRIPT = test_tool.get('script', 'make_random_files.py')
            TEST_RECURSIVE = test_tool.get('recursive', False)
            TEST_DEPTH = test_tool.get('depth', 2)
            
            logging.info("Custom configuration loaded from config.json")
        except Exception as e:
            logging.warning(f"Failed to load config.json: {e}")
    else:
        logging.info("No config.json found, using default categories")

# Default values
MIN_FILES_SCAN = 3
SIMILARITY_THRESHOLD = 0.6
MAX_SCAN_RESULTS = 20
MAX_SEARCH_RESULTS = 20
SCAN_DEPTH_LIMIT = 3
LOG_LEVEL = 'INFO'
TEST_ENV_DIRS = 3
TEST_ENV_FILES_PER_DIR = 15
ENABLE_COLORS = True
TEST_SCRIPT = 'make_random_files.py'
TEST_RECURSIVE = False
TEST_DEPTH = 2
ADVANCED_DEPTH = 3
DEFAULT_ADVANCED = False

# Define file categories based on extensions
CATEGORIES = {
    'music': ['mp3', 'wav', 'flac', 'aac', 'ogg', 'm4a'],
    'videos': ['mp4', 'avi', 'mkv', 'mov', 'wmv', 'flv', 'webm'],
    'images': ['jpg', 'jpeg', 'png', 'gif', 'bmp', 'tiff', 'webp', 'svg'],
    'documents': ['doc', 'docx', 'txt', 'rtf', 'odt', 'pdf'],
    'spreadsheets': ['xls', 'xlsx', 'csv', 'ods'],
    'presentations': ['ppt', 'pptx', 'odp'],
    'archives': ['zip', 'rar', '7z', 'tar', 'gz', 'bz2'],
    'executables': ['exe', 'msi', 'bat', 'cmd', 'sh', 'jar'],
    'code': ['py', 'js', 'html', 'css', 'java', 'cpp', 'c', 'php', 'rb'],
    'fonts': ['ttf', 'otf', 'woff', 'woff2'],
    'others': []  # Catch-all for unrecognized extensions
}

def get_category(extension):
    for category, exts in CATEGORIES.items():
        if extension.lower() in exts:
            return category
    return 'others'

def find_folders_needing_organization(search_root=None, min_files=None):
    """
    Find folders that likely need file organization.
    Criteria: folders with at least min_files files in the root directory.
    """
    if min_files is None:
        min_files = MIN_FILES_SCAN
    
    if search_root is None:
        drive = os.path.splitdrive(os.getcwd())[0]
        search_root = drive + '\\' if drive else 'C:\\'
    
    needing_folders = []
    
    try:
        for root, dirs, files in os.walk(search_root):
            # Skip system folders or too deep
            if root.count(os.sep) - search_root.count(os.sep) > SCAN_DEPTH_LIMIT:  # Limit depth
                dirs[:] = []  # Don't go deeper
                continue
            
            file_count = sum(1 for f in files if os.path.isfile(os.path.join(root, f)))
            if file_count >= min_files:
                needing_folders.append((root, file_count))
                if len(needing_folders) >= 50:  # Limit results
                    break
    except PermissionError:
        logging.warning("Permission denied while scanning some directories.")
    
    # Sort by file count descending
    needing_folders.sort(key=lambda x: x[1], reverse=True)
    return needing_folders[:MAX_SCAN_RESULTS]

def paginated_selection(items, prompt_text):
    """Display items with pagination and let user select."""
    page_size = 10
    current_page = 0
    total_pages = (len(items) + page_size - 1) // page_size
    
    while True:
        start = current_page * page_size
        end = min(start + page_size, len(items))
        page_items = items[start:end]
        
        print(f"\n{Colors.CYAN}{prompt_text} (Page {current_page + 1}/{total_pages}){Colors.RESET}")
        for i, item in enumerate(page_items, 1):
            if len(item) == 2:
                print(f"{Colors.GREEN}{start + i}.{Colors.RESET} {item[0]} {Colors.YELLOW}(similarity: {item[1]:.2f}){Colors.RESET}")
            else:
                print(f"{Colors.GREEN}{start + i}.{Colors.RESET} {item[0]} {Colors.YELLOW}({item[1]} files){Colors.RESET}")
        
        choice = input(f"{Colors.MAGENTA}Select number, 'n' next, 'p' previous, 'q' quit: {Colors.RESET}").strip().lower()
        
        if choice == 'q':
            return None
        elif choice == 'n' and current_page < total_pages - 1:
            current_page += 1
        elif choice == 'p' and current_page > 0:
            current_page -= 1
        else:
            try:
                num = int(choice)
                if 1 <= num <= len(page_items):
                    return items[start + num - 1][0]
                else:
                    print(f"{Colors.RED}Invalid number.{Colors.RESET}")
            except ValueError:
                print(f"{Colors.RED}Invalid input.{Colors.RESET}")

def scan_and_select_folder(search_root=None):
    """
    Scan for folders needing organization and let user select one.
    """
    logging.info("Scanning device for folders that may need file organization...")
    needing_folders = find_folders_needing_organization(search_root)
    
    if not needing_folders:
        logging.error("No folders found that need organization.")
        return None
    
    return paginated_selection(needing_folders, "Found folders that may need organization")

def organize_files(directory, dry_run=False, recursive=False):
    files_by_category = defaultdict(list)
    summary = {
        'directory': directory,
        'timestamp': datetime.datetime.now().isoformat(),
        'folders_created': [],
        'files_moved': [],
        'total_files': 0,
        'dry_run': dry_run
    }
    
    def scan_directory(dir_path):
        for filename in os.listdir(dir_path):
            filepath = os.path.join(dir_path, filename)
            if os.path.isfile(filepath) and filename != os.path.basename(__file__):
                _, ext = os.path.splitext(filename)
                ext = ext.lstrip('.')
                category = get_category(ext)
                files_by_category[category].append(filepath)
            elif recursive and os.path.isdir(filepath) and not filename.startswith('.'):
                scan_directory(filepath)
    
    scan_directory(directory)
    
    # Create folders and move files
    for category, files in files_by_category.items():
        if files:
            folder_path = os.path.join(directory, category)
            if not os.path.exists(folder_path):
                if not dry_run:
                    os.makedirs(folder_path, exist_ok=True)
                summary['folders_created'].append(category)
            for filepath in files:
                filename = os.path.basename(filepath)
                dest_path = os.path.join(folder_path, filename)
                if not dry_run:
                    shutil.move(filepath, dest_path)
                summary['files_moved'].append({'filename': filename, 'category': category, 'source': filepath, 'destination': dest_path})
                print(f"{Colors.GREEN}{'Would move' if dry_run else 'Moved'} {filename} to {category}/{Colors.RESET}")
    
    summary['total_files'] = len(summary['files_moved'])
    
    if not dry_run:
        # Write summary to file
        summary_file = os.path.join(directory, 'organization_summary.txt')
        with open(summary_file, 'w') as f:
            f.write("File Organization Summary\n")
            f.write("=" * 30 + "\n")
            f.write(f"Directory: {summary['directory']}\n")
            f.write(f"Timestamp: {summary['timestamp']}\n")
            f.write(f"Total files organized: {summary['total_files']}\n")
            f.write(f"Folders created: {', '.join(summary['folders_created'])}\n\n")
            f.write("Files moved:\n")
            for move in summary['files_moved']:
                f.write(f"  - {move['filename']} -> {move['category']}/\n")
        
        # Save undo info
        undo_file = os.path.join(directory, '.undo.json')
        with open(undo_file, 'w') as f:
            json.dump(summary, f, indent=2)
        
        logging.info(f"Summary written to {summary_file}")
        logging.info(f"Undo info saved to {undo_file}")
    
    return summary

def undo_last_operation(directory):
    undo_file = os.path.join(directory, '.undo.json')
    if not os.path.exists(undo_file):
        logging.error("No undo information found.")
        return
    
    try:
        with open(undo_file, 'r') as f:
            summary = json.load(f)
        
        logging.info("Undoing last organization...")
        for move in reversed(summary['files_moved']):
            src = move['destination']
            dst = move['source']
            if os.path.exists(src):
                shutil.move(src, dst)
                print(f"{Colors.GREEN}Moved back {move['filename']} to {dst}{Colors.RESET}")
        
        # Remove created folders if empty
        for category in summary['folders_created']:
            folder_path = os.path.join(directory, category)
            if os.path.exists(folder_path) and not os.listdir(folder_path):
                os.rmdir(folder_path)
                print(f"{Colors.GREEN}Removed empty folder {category}/{Colors.RESET}")
        
        os.remove(undo_file)
        os.remove(os.path.join(directory, 'organization_summary.txt'))
        logging.info("Undo complete.")
    except Exception as e:
        logging.error(f"Undo failed: {e}")

def find_similar_folders(target_name, search_root=None):
    """
    Find folders with names similar to target_name starting from search_root.
    If search_root is None, uses the drive root of current directory.
    Returns a list of tuples: (folder_path, similarity_score)
    """
    if search_root is None:
        drive = os.path.splitdrive(os.getcwd())[0]
        search_root = drive + '\\' if drive else 'C:\\'
    
    similar_folders = []
    target_lower = target_name.lower()
    
    try:
        for root, dirs, files in os.walk(search_root):
            for dir_name in dirs:
                dir_lower = dir_name.lower()
                # Calculate similarity ratio
                ratio = difflib.SequenceMatcher(None, target_lower, dir_lower).ratio()
                if ratio > SIMILARITY_THRESHOLD:  # Threshold for similarity
                    full_path = os.path.join(root, dir_name)
                    similar_folders.append((full_path, ratio))
                    if len(similar_folders) >= 50:  # Limit to prevent too many
                        break
            if len(similar_folders) >= 50:
                break
    except PermissionError:
        logging.warning("Permission denied while searching some directories.")
    
    # Sort by similarity score descending
    similar_folders.sort(key=lambda x: x[1], reverse=True)
    return similar_folders[:MAX_SEARCH_RESULTS]  # Return top matches

def show_stats(directory):
    """Show file statistics for the directory."""
    if not os.path.isdir(directory):
        logging.error(f"Directory '{directory}' does not exist.")
        return
    
    stats = defaultdict(int)
    total_files = 0
    
    for filename in os.listdir(directory):
        filepath = os.path.join(directory, filename)
        if os.path.isfile(filepath):
            _, ext = os.path.splitext(filename)
            ext = ext.lstrip('.')
            category = get_category(ext)
            stats[category] += 1
            total_files += 1
    
    print(f"{Colors.CYAN}File Statistics for {directory}:{Colors.RESET}")
    print(f"Total files: {total_files}")
    for category, count in sorted(stats.items()):
        print(f"  {category}: {count} files")
    print()

def learn_patterns(directory, depth=3):
    """
    Learn file organization patterns from existing directory structure.
    Returns a dict mapping extensions to preferred folder names.
    """
    patterns = defaultdict(Counter)
    
    def scan_for_patterns(dir_path, current_depth=0):
        if current_depth > depth:
            return
        try:
            for item in os.listdir(dir_path):
                item_path = os.path.join(dir_path, item)
                if os.path.isfile(item_path):
                    _, ext = os.path.splitext(item)
                    ext = ext.lstrip('.').lower()
                    if ext:
                        # Get relative path from root
                        rel_path = os.path.relpath(dir_path, directory)
                        if rel_path == '.':
                            folder = 'root'
                        else:
                            folder = rel_path.split(os.sep)[0]  # Top-level folder
                        patterns[ext][folder] += 1
                elif os.path.isdir(item_path) and current_depth < depth:
                    scan_for_patterns(item_path, current_depth + 1)
        except PermissionError:
            pass
    
    scan_for_patterns(directory)
    
    # For each extension, find the most common folder
    learned_patterns = {}
    for ext, folder_counts in patterns.items():
        if folder_counts:
            # Use heap to find the most common
            most_common = heapq.nlargest(1, folder_counts.items(), key=lambda x: x[1])
            learned_patterns[ext] = most_common[0][0]
    
    return learned_patterns

def organize_files_advanced(directory, dry_run=False, recursive=False, depth=3, json_output=False):
    """
    Organize files using learned patterns from existing structure.
    """
    logging.info("Learning patterns from existing directory structure...")
    patterns = learn_patterns(directory, depth)
    
    files_by_folder = defaultdict(list)
    moved = []
    not_moved = []
    
    def scan_directory(dir_path):
        for filename in os.listdir(dir_path):
            filepath = os.path.join(dir_path, filename)
            if os.path.isfile(filepath) and filename != os.path.basename(__file__):
                _, ext = os.path.splitext(filename)
                ext = ext.lstrip('.').lower()
                if ext in patterns:
                    target_folder = patterns[ext]
                    if target_folder == 'root':
                        target_folder = ''  # Root means don't move
                    files_by_folder[target_folder].append(filepath)
                else:
                    not_moved.append(filename)
            elif recursive and os.path.isdir(filepath) and not filename.startswith('.'):
                scan_directory(filepath)
    
    scan_directory(directory)
    
    # Create folders and move files
    for target_folder, files in files_by_folder.items():
        if files and target_folder:
            folder_path = os.path.join(directory, target_folder)
            if not os.path.exists(folder_path):
                if not dry_run:
                    os.makedirs(folder_path, exist_ok=True)
            for filepath in files:
                filename = os.path.basename(filepath)
                dest_path = os.path.join(folder_path, filename)
                if not dry_run:
                    shutil.move(filepath, dest_path)
                moved.append({'filename': filename, 'source': filepath, 'destination': dest_path})
                print(f"{Colors.GREEN}{'Would move' if dry_run else 'Moved'} {filename} to {target_folder}/{Colors.RESET}")
        elif files and not target_folder:
            # Files that should stay in root
            for filepath in files:
                filename = os.path.basename(filepath)
                not_moved.append(filename)
    
    result = {
        'Moved': moved,
        'NotMoved': not_moved
    }
    
    if json_output:
        print(json.dumps(result, indent=2))
    
    return result

def organize_directory(directory, advanced=False, recursive=False, dry_run=False, depth=3, json_output=False):
    """
    Library function to organize a directory.
    Returns summary dict or JSON string if json_output=True.
    """
    if advanced:
        result = organize_files_advanced(directory, dry_run=dry_run, recursive=recursive, depth=depth, json_output=json_output)
    else:
        result = organize_files(directory, dry_run=dry_run, recursive=recursive)
    
    if json_output and not advanced:
        # Convert regular result to JSON format
        moved = []
        not_moved = []
        for move in result.get('files_moved', []):
            moved.append({
                'filename': move['filename'],
                'source': move['source'],
                'destination': move['destination']
            })
        result = {'Moved': moved, 'NotMoved': not_moved}
        return json.dumps(result, indent=2)
    
    return result

def resolve_directory(user_input, search_root=None):
    """
    Resolve the directory from user input. If it's a full path, use it.
    Otherwise, search for similar folder names.
    """
    if os.path.isdir(user_input):
        return user_input
    
    # If not a full path, treat as folder name and search
    logging.info(f"Directory '{user_input}' not found. Searching for similar folder names...")
    similar_folders = find_similar_folders(user_input, search_root)
    
    if not similar_folders:
        logging.error(f"No similar folders found for '{user_input}'.")
        return None
    
    return paginated_selection(similar_folders, f"Similar folders for '{user_input}'")

def main():
    load_config()
    log_file = setup_logging()
    logging.info("SmartFileOrganizer Tool started")
    
    parser = argparse.ArgumentParser(description=f"{Colors.CYAN}SmartFileOrganizer{Colors.RESET} - Professional file organization tool.")
    parser.add_argument('directory', nargs='?', default=None, help="Directory to organize (full path or folder name)")
    parser.add_argument('--scan', action='store_true', help="Scan device for folders needing organization and select one")
    parser.add_argument('--recursive', action='store_true', help="Organize files recursively in subdirectories")
    parser.add_argument('--dry-run', action='store_true', help="Preview changes without actually moving files")
    parser.add_argument('--undo', action='store_true', help="Undo the last organization operation")
    parser.add_argument('--create-test-env', action='store_true', help="Create a test environment with random files for testing")
    parser.add_argument('--stats', action='store_true', help="Show file statistics for the specified directory")
    parser.add_argument('--drive', type=str, help="Specify drive letter to search on (e.g., D:)")
    parser.add_argument('--advanced', action='store_true', help="Use advanced pattern learning to organize files")
    parser.add_argument('--depth', type=int, default=ADVANCED_DEPTH, help=f"Depth for advanced scanning (default: {ADVANCED_DEPTH})")
    parser.add_argument('--json', action='store_true', help="Output results in JSON format")
    parser.add_argument('--version', action='version', version='SmartFileOrganizer v2.0')
    args = parser.parse_args()
    
    if args.undo:
        if args.directory:
            undo_last_operation(args.directory)
        else:
            logging.error("Please specify the directory to undo.")
        return
    
    if args.create_test_env:
        import subprocess
        test_script = os.path.join(os.path.dirname(__file__), TEST_SCRIPT)
        if os.path.exists(test_script):
            print("Creating test environment...")
            cmd = [sys.executable, test_script, '--num-dirs', str(TEST_ENV_DIRS), '--files-per-dir', str(TEST_ENV_FILES_PER_DIR), '--depth', str(TEST_DEPTH)]
            if TEST_RECURSIVE:
                cmd.append('--recursive')
            subprocess.run(cmd)
            print("Test environment created. You can now test the organizer.")
        else:
            logging.error("Test script not found.")
        return
    
    if args.stats:
        if args.directory:
            show_stats(args.directory)
        else:
            show_stats(os.getcwd())
        return
    
    if args.scan:
        search_root = args.drive + '\\' if args.drive else None
        current_dir = scan_and_select_folder(search_root)
    elif args.directory:
        search_root = args.drive + '\\' if args.drive else None
        current_dir = resolve_directory(args.directory, search_root)
    else:
        # Default to current directory if no args
        current_dir = os.getcwd()
    
    if current_dir is None:
        logging.info("Operation cancelled.")
        return
    
    # Check if directory exists
    if not os.path.isdir(current_dir):
        logging.error(f"Error: Directory '{current_dir}' does not exist.")
        return
    
    # Confirmation
    if args.dry_run:
        print(f"{Colors.YELLOW}This is a dry run. No files will be moved.{Colors.RESET}")
    else:
        response = input(f"{Colors.YELLOW}This will organize files in '{current_dir}' into categorized folders. Proceed? (y/n): {Colors.RESET}").strip().lower()
        if response != 'y':
            logging.info("Operation cancelled.")
            return
    
    logging.info("Starting file organization...")
    if args.advanced:
        summary = organize_files_advanced(current_dir, dry_run=args.dry_run, recursive=args.recursive, depth=args.depth, json_output=args.json)
    else:
        summary = organize_files(current_dir, dry_run=args.dry_run, recursive=args.recursive)
    logging.info("File organization complete.")
    
    if not args.dry_run:
        # Print suggestions
        print(f"\n{Colors.CYAN}Tool Enhancements Available:{Colors.RESET}")
        print(f"{Colors.BLUE}- Use --recursive for subdirectories{Colors.RESET}")
        print(f"{Colors.BLUE}- Use --dry-run to preview changes{Colors.RESET}")
        print(f"{Colors.BLUE}- Use --undo to revert last operation{Colors.RESET}")
        print(f"{Colors.BLUE}- Customize categories in config.json{Colors.RESET}")
        print(f"{Colors.BLUE}- Check logs/ for detailed execution logs{Colors.RESET}")
        print(f"{Colors.BLUE}- Review organization_summary.txt for changes{Colors.RESET}")
    
    logging.info(f"Logs saved to {log_file}")

if __name__ == "__main__":
    main()
