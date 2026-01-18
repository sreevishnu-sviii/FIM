import os
import hashlib
import json

# Constants
MONITORED_FOLDER = "./data"
BASELINE_FILE = "baseline.json_2"


def calculate_file_hash(filepath):
    """Calculates the SHA-256 hash of a file."""
    sha256_hash = hashlib.sha256()

    with open(filepath, "rb") as f:
        # Read the file in chunks to avoid using too much memory
        while True:
            data = f.read(4096)
            if not data:
                break
            sha256_hash.update(data)

    return sha256_hash.hexdigest()


def create_baseline():
    """Iterates through files and saves their hashes."""
    baseline = {}

    print(f"Calculating hashes for files in {MONITORED_FOLDER}...")

    # os.walk yields a 3-tuple (dirpath, dirnames, filenames)
    for root, dirs, files in os.walk(MONITORED_FOLDER):
        for filename in files:
            filepath = os.path.join(root, filename)
            file_hash = calculate_file_hash(filepath)

            # Store relative path to make it cleaner
            baseline[filepath] = file_hash
            print(f"Computed hash for: {filename}")

    # Save the dictionary to a JSON file
    with open(BASELINE_FILE, "w") as f:
        json.dump(baseline, f, indent=4)

    print(f"\nBaseline created! Saved to {BASELINE_FILE}")


if __name__ == "__main__":
    create_baseline()