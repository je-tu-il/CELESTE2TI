
import sys
import os
import argparse
import subprocess

# Import from local consolidated modules
from utils import find_source_file, inject_map_to_file

def build_project(source_dir):
    # Minimal build logic here (moved from build_helper)
    try:
        if not os.path.exists(os.path.join(source_dir, "makefile")):
             # search deeper?
             pass 
        print(f"Building in {source_dir}...")
        subprocess.run(["make"], cwd=source_dir, shell=True, check=True)
        return True
    except Exception as e:
        print(f"Build failed: {e}")
        return False

def main():
    parser = argparse.ArgumentParser(description="Celeste Map Compiler (Map.bin -> Source + Build)")
    parser.add_argument("source_dir", nargs="?", default=".", help="Directory containing the project (makefile & source)")
    parser.add_argument("input_map", nargs="?", default="map.bin", help="Input map file (default: map.bin)")
    parser.add_argument("--no-build", action="store_true", help="Skip the 'make' step, only inject map")
    
    args = parser.parse_args()
    
    print(f"Compiler: Targeting '{args.source_dir}' with map '{args.input_map}'...")
    
    # 1. Locate Source
    if os.path.isfile(args.source_dir):
        # User pointed to emu.cpp directly?
        src = args.source_dir
        project_dir = os.path.dirname(os.path.dirname(os.path.dirname(src))) # simplistic unwind
    else:
        # Search inside dir
        candidates = [
            os.path.join(args.source_dir, "src", "emu.cpp"),
            os.path.join(args.source_dir, "celeste", "source", "src", "emu.cpp"),
            os.path.join(args.source_dir, "emu.cpp"),
        ]
        src = None
        for c in candidates:
            if os.path.exists(c):
                src = c
                break
        
        # Project Dir (where makefile is) logic
        # Assuming typical structure: source/src/emu.cpp -> makefile in source/
        if src:
            project_dir = os.path.dirname(os.path.dirname(src)) 
            if not os.path.exists(os.path.join(project_dir, "makefile")):
                 # Maybe wait, structure is complex.
                 # Let's trust build_project to find makefile if we give it args.source_dir or a subdir
                 project_dir = args.source_dir # Try root first
        else:
             print(f"ERROR: Could not find emu.cpp in {args.source_dir}")
             sys.exit(1)

    # 2. Inject Map
    if not os.path.exists(args.input_map):
        print(f"ERROR: Map file '{args.input_map}' not found.")
        sys.exit(1)
        
    print(f"Injecting {args.input_map} into {src}...")
    with open(args.input_map, "rb") as f:
        map_data = f.read()

    if not inject_map_to_file(src, map_data):
        print("ERROR: Injection failed.")
        sys.exit(1)
        
    # 3. Build
    if not args.no_build:
        print("\nBuilding Project...")
        # Try finding makefile in typical spots
        build_targets = [
            args.source_dir,
            os.path.join(args.source_dir, "celeste", "source"),
            os.path.join(args.source_dir, "source"),
            project_dir
        ]
        
        build_success = False
        for target in build_targets:
            if os.path.exists(os.path.join(target, "makefile")):
                if build_project(target):
                    build_success = True
                    break
        
        if not build_success:
            print("\nWARNING: Could not compile. 'makefile' not found or 'make' failed.")
            print("Map was injected, but binary was not updated.")
            sys.exit(1)
            
    else:
        print("\nSkipping build as requested.")
        print("Map injected. Please compile manually.")

if __name__ == "__main__":
    main()
