#!/usr/bin/env python3
import argparse
import os
import sys
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor, as_completed
from threading import Lock
from typing import List, Tuple
from collections import Counter


# Global lock for directory creation
dir_creation_lock = Lock()


def count_words(line: str) -> int:
    """Count words in a line."""
    return len(line.split())


def create_unique_labels(proportions: List[str]) -> List[str]:
    """
    Create unique labels for proportions. If there are duplicates,
    append _a, _b, _c, etc.

    Example: ["50", "50"] -> ["50_a", "50_b"]
             ["33", "33", "34"] -> ["33_a", "33_b", "34"]
    """
    label_counts = Counter(proportions)
    labels = []
    suffix_counters = {}

    for prop in proportions:
        if label_counts[prop] > 1:
            # This proportion appears multiple times, add suffix
            if prop not in suffix_counters:
                suffix_counters[prop] = 0

            suffix = chr(ord('a') + suffix_counters[prop])
            labels.append(f"{prop}_{suffix}")
            suffix_counters[prop] += 1
        else:
            # Unique proportion, no suffix needed
            labels.append(prop)

    return labels


def process_file(file_path: Path, input_dir: Path, output_dir: Path,
                proportions: List[float], proportion_labels: List[str]) -> Tuple[bool, str]:
    """
    Process a single file and split it according to proportions in a streaming fashion.
    Returns (success, message) tuple.
    """
    try:
        # First pass: count total words with error handling
        total_words = 0
        encoding = 'utf-8'

        try:
            with open(file_path, 'r', encoding=encoding, errors='replace') as f:
                for line in f:
                    total_words += count_words(line)
        except UnicodeDecodeError:
            # Try with latin-1 as fallback
            encoding = 'latin-1'
            with open(file_path, 'r', encoding=encoding, errors='replace') as f:
                for line in f:
                    total_words += count_words(line)

        if total_words == 0:
            return True, f"Skipped (empty): {file_path.name}"

        # Calculate target word counts for each proportion
        total_prop = sum(proportions)
        targets = [(p / total_prop) * total_words for p in proportions]
        cumulative_targets = [sum(targets[:i+1]) for i in range(len(targets))]

        # Get relative path to preserve directory structure
        rel_path = file_path.relative_to(input_dir)

        # Prepare output files
        output_files = []
        try:
            for label in proportion_labels:
                chunk_dir = output_dir / label
                output_file_path = chunk_dir / rel_path

                # Thread-safe directory creation
                with dir_creation_lock:
                    output_file_path.parent.mkdir(parents=True, exist_ok=True)

                output_files.append(open(output_file_path, 'w', encoding=encoding,
                                       buffering=8192*8))  # 64KB buffer for large files
        except IOError as e:
            # Close any files that were opened
            for f in output_files:
                try:
                    f.close()
                except:
                    pass
            return False, f"Failed to create output for {file_path.name}: {str(e)}"

        try:
            # Second pass: stream and split
            current_words = 0
            current_chunk_idx = 0

            with open(file_path, 'r', encoding=encoding, errors='replace',
                     buffering=8192*8) as f:  # 64KB buffer
                for line in f:
                    line_words = count_words(line)

                    # Write to current chunk
                    output_files[current_chunk_idx].write(line)
                    current_words += line_words

                    # Check if we should move to next chunk after this complete line
                    if (current_chunk_idx < len(cumulative_targets) - 1 and
                        current_words >= cumulative_targets[current_chunk_idx]):
                        current_chunk_idx += 1

            return True, f"Processed: {file_path.name}"

        finally:
            # Always close all output files
            for f in output_files:
                try:
                    f.close()
                except:
                    pass

    except Exception as e:
        return False, f"Error processing {file_path.name}: {str(e)}"


def main():
    parser = argparse.ArgumentParser(
        description='Split text files by word proportion',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  %(prog)s input/ output/ "16,84" 4
  %(prog)s /data/texts /data/split "33,33,34" 8
  %(prog)s data/ split/ "50,50" 2  # Creates 50_a/ and 50_b/
        """
    )
    parser.add_argument('input_dir', type=str, help='Input directory containing text files')
    parser.add_argument('output_dir', type=str, help='Output directory for split files')
    parser.add_argument('proportions', type=str,
                       help='Comma-separated proportions (e.g., "16,84" or "20,30,50")')
    parser.add_argument('n_proc', type=int, help='Number of threads for parallel processing')

    args = parser.parse_args()

    # Validate n_proc
    if args.n_proc < 1:
        print("Error: n_proc must be at least 1")
        sys.exit(1)

    # Parse and validate proportions
    try:
        proportion_strings = [x.strip() for x in args.proportions.split(',')]
        proportions = [float(x) for x in proportion_strings]

        if len(proportions) < 2:
            print("Error: Need at least 2 proportions")
            sys.exit(1)

        if any(p <= 0 for p in proportions):
            print("Error: All proportions must be positive")
            sys.exit(1)

        # Create unique labels for output directories
        proportion_labels = create_unique_labels(proportion_strings)

    except ValueError as e:
        print(f"Error parsing proportions: {e}")
        sys.exit(1)

    # Setup paths
    input_dir = Path(args.input_dir)
    output_dir = Path(args.output_dir)

    if not input_dir.exists():
        print(f"Error: Input directory does not exist: {input_dir}")
        sys.exit(1)

    if not input_dir.is_dir():
        print(f"Error: Input path is not a directory: {input_dir}")
        sys.exit(1)

    output_dir.mkdir(parents=True, exist_ok=True)

    # Find all .txt files
    print("Scanning for .txt files...")
    txt_files = list(input_dir.rglob('*.txt'))

    if not txt_files:
        print(f"No .txt files found in {input_dir}")
        return

    print(f"Found {len(txt_files)} text files")
    print(f"Splitting with proportions: {proportions} (normalized: {[f'{p/sum(proportions)*100:.1f}%' for p in proportions]})")
    print(f"Using {args.n_proc} threads")
    print(f"Output directories: {', '.join(proportion_labels)}")
    print("-" * 60)

    # Process files in parallel with progress tracking
    successful = 0
    failed = 0

    with ThreadPoolExecutor(max_workers=args.n_proc) as executor:
        # Submit all tasks
        future_to_file = {
            executor.submit(process_file, file_path, input_dir, output_dir,
                          proportions, proportion_labels): file_path
            for file_path in txt_files
        }

        # Process completed tasks as they finish
        for future in as_completed(future_to_file):
            success, message = future.result()

            if success:
                successful += 1
            else:
                failed += 1
                print(f"ERROR: {message}", file=sys.stderr)

            # Progress indicator
            total_processed = successful + failed
            if total_processed % max(1, len(txt_files) // 20) == 0 or total_processed == len(txt_files):
                print(f"Progress: {total_processed}/{len(txt_files)} files "
                      f"({total_processed/len(txt_files)*100:.1f}%)")

    print("-" * 60)
    print(f"Processing complete!")
    print(f"  Successful: {successful}")
    print(f"  Failed: {failed}")
    print(f"  Output saved to: {output_dir}")

    if failed > 0:
        sys.exit(1)


if __name__ == '__main__':
    main()