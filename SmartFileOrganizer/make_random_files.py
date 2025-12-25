import os
import random
import string
import argparse

# Define all extensions from the CATEGORIES in SmartFileOrganizer.py
EXTENSIONS = [
    'mp3', 'wav', 'flac', 'aac', 'ogg', 'm4a',  # music
    'mp4', 'avi', 'mkv', 'mov', 'wmv', 'flv', 'webm',  # videos
    'jpg', 'jpeg', 'png', 'gif', 'bmp', 'tiff', 'webp', 'svg',  # images
    'doc', 'docx', 'txt', 'rtf', 'odt', 'pdf',  # documents
    'xls', 'xlsx', 'csv', 'ods',  # spreadsheets
    'ppt', 'pptx', 'odp',  # presentations
    'zip', 'rar', '7z', 'tar', 'gz', 'bz2',  # archives
    'exe', 'msi', 'bat', 'cmd', 'sh', 'jar',  # executables
    'py', 'js', 'html', 'css', 'java', 'cpp', 'c', 'php', 'rb',  # code
    'ttf', 'otf', 'woff', 'woff2',  # fonts
    'xyz', 'abc', 'def'  # others
]

# Categories mapping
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
    'others': ['xyz', 'abc', 'def']
}

# Reverse mapping for quick lookup
EXT_TO_CATEGORY = {}
for cat, exts in CATEGORIES.items():
    for ext in exts:
        EXT_TO_CATEGORY[ext] = cat

# Name templates for meaningful names
NAME_TEMPLATES = {
    'music': ['song', 'track', 'tune', 'melody', 'audio'],
    'videos': ['video', 'movie', 'clip', 'film', 'show'],
    'images': ['photo', 'picture', 'image', 'pic', 'shot'],
    'documents': ['document', 'doc', 'file', 'text', 'report'],
    'spreadsheets': ['sheet', 'spreadsheet', 'data', 'table', 'excel'],
    'presentations': ['presentation', 'slide', 'ppt', 'deck', 'powerpoint'],
    'archives': ['archive', 'zipfile', 'compressed', 'bundle', 'package'],
    'executables': ['program', 'app', 'exe', 'software', 'tool'],
    'code': ['script', 'code', 'program', 'source', 'module'],
    'fonts': ['font', 'typeface', 'glyph', 'letter', 'textfont'],
    'others': ['file', 'data', 'item', 'object', 'element']
}

def generate_filename(ext):
    """Generate a meaningful filename based on extension, sometimes with random chars for malware testing."""
    category = EXT_TO_CATEGORY.get(ext, 'others')
    prefix = random.choice(NAME_TEMPLATES[category])
    number = random.randint(1, 100)
    name = f"{prefix}{number}"
    # 10% chance to add random chars for malware scanner testing
    if random.random() < 0.1:
        random_suffix = ''.join(random.choices(string.ascii_letters + string.digits, k=random.randint(3, 8)))
        name += random_suffix
    return name

def create_test_files(directory, num_files=20, min_size=0, max_size=1024):
    """Create random files with random extensions in the directory."""
    created_files = []
    for _ in range(num_files):
        ext = random.choice(EXTENSIONS)
        name = generate_filename(ext)
        filename = f"{name}.{ext}"
        filepath = os.path.join(directory, filename)
        # Ensure no overwrite
        while os.path.exists(filepath):
            name = generate_filename(ext)
            filename = f"{name}.{ext}"
            filepath = os.path.join(directory, filename)
        with open(filepath, 'w') as f:
            if max_size > 0:
                size = random.randint(min_size, max_size)
                content = ''.join(random.choices(string.ascii_letters + string.digits + ' \n', k=size))
                f.write(content)
            else:
                f.write("")  # Create empty file
        created_files.append(filename)
        print(f"Created {filename}")
    return created_files

def create_test_environment(base_dir, num_dirs=3, files_per_dir=10, recursive=False, depth=2, min_size=0, max_size=1024):
    """Create a test environment with multiple directories containing random files."""
    def create_recursive_dirs(current_dir, current_depth):
        if current_depth <= 0:
            create_test_files(current_dir, files_per_dir, min_size, max_size)
            return
        
        # Create files in current dir
        create_test_files(current_dir, files_per_dir // 2, min_size, max_size)
        
        # Create subdirs
        for i in range(max(1, num_dirs // depth)):
            sub_dir_name = f"sub_folder_{i+1}_depth_{current_depth}"
            sub_dir_path = os.path.join(current_dir, sub_dir_name)
            os.makedirs(sub_dir_path, exist_ok=True)
            print(f"Created directory: {sub_dir_path}")
            create_recursive_dirs(sub_dir_path, current_depth - 1)
    
    test_dirs = []
    for i in range(num_dirs):
        dir_name = f"test_folder_{i+1}"
        dir_path = os.path.join(base_dir, dir_name)
        os.makedirs(dir_path, exist_ok=True)
        print(f"Created directory: {dir_path}")
        if recursive:
            create_recursive_dirs(dir_path, depth)
        else:
            create_test_files(dir_path, files_per_dir, min_size, max_size)
        test_dirs.append(dir_path)
    return test_dirs

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Test File Generator for SmartFileOrganizer")
    parser.add_argument('directory', nargs='?', default=os.getcwd(), help="Directory to create test files in")
    parser.add_argument('--num-files', type=int, default=20, help="Number of files to create")
    parser.add_argument('--min-file-size', type=int, default=0, help="Minimum size of each file in characters")
    parser.add_argument('--max-file-size', type=int, default=1024, help="Maximum size of each file in characters (0 for empty)")
    parser.add_argument('--num-dirs', type=int, default=0, help="Number of test directories to create (0 to create files in specified directory)")
    parser.add_argument('--files-per-dir', type=int, default=10, help="Files per directory when creating multiple dirs")
    parser.add_argument('--recursive', action='store_true', help="Create recursive subdirectories for testing --recursive option")
    parser.add_argument('--depth', type=int, default=2, help="Depth of recursive subdirectories")
    
    args = parser.parse_args()
    
    if args.num_dirs > 0:
        test_dirs = create_test_environment(args.directory, args.num_dirs, args.files_per_dir, args.recursive, args.depth, args.min_file_size, args.max_file_size)
        print(f"Test environment created with {len(test_dirs)} directories.")
    else:
        created_files = create_test_files(args.directory, args.num_files, args.min_file_size, args.max_file_size)
        print(f"Created {len(created_files)} test files in {args.directory}.")
