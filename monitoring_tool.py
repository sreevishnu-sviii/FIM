import os
import hashlib
import json
import time
from datetime import datetime

# Constants
MONITORED_FOLDER = "./data"
BASELINE_FILE = "baseline.json"
LOG_FILE = "log.txt"
CHECK_INTERVAL = 3  # Time in seconds between checks


def calculate_file_hash(filepath):
    """Calculates the SHA-256 hash of a file."""
    sha256_hash = hashlib.sha256()
    try:
        with open(filepath, "rb") as f:
            for byte_block in iter(lambda: f.read(4096), b""):
                sha256_hash.update(byte_block)
        return sha256_hash.hexdigest()
    except FileNotFoundError:
        return None


def load_baseline():
    """Loads the baseline dictionary from the JSON file."""
    try:
        with open(BASELINE_FILE, "r") as f:
            return json.load(f)
    except FileNotFoundError:
        print("Error: Baseline file not found. Please run the baseline creation script first.")
        return {}


def log_alert(message):
    """Logs the alert message to a text file with a timestamp."""
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    formatted_message = f"[{timestamp}] {message}"

    # Print to console so we can see it live
    print(formatted_message)

    # Append to the log file ('a' mode)
    with open(LOG_FILE, "a") as f:
        f.write(formatted_message + "\n")


def start_monitoring():
    """Continuously checks for file changes against the baseline."""
    print(f"👀 Monitoring started on: {MONITORED_FOLDER}")
    print(f"📝 Logging alerts to: {LOG_FILE}")
    print("Press Ctrl+C to stop.")

    baseline = load_baseline()
    if not baseline:
        return

    try:
        while True:
            time.sleep(CHECK_INTERVAL)

            current_files_state = {}
            for root, dirs, files in os.walk(MONITORED_FOLDER):
                for filename in files:
                    filepath = os.path.join(root, filename)
                    current_hash = calculate_file_hash(filepath)
                    current_files_state[filepath] = current_hash

            # 1. Check for Modified and New Files
            for filepath, current_hash in current_files_state.items():
                if filepath in baseline:
                    if current_hash != baseline[filepath]:
                        log_alert(f"[MODIFIED] ⚠️  {filepath} has been changed!")
                        baseline[filepath] = current_hash
                else:
                    log_alert(f"[NEW] ✨ {filepath} has been created!")
                    baseline[filepath] = current_hash

            # 2. Check for Deleted Files
            for filepath in list(baseline.keys()):
                if filepath not in current_files_state:
                    log_alert(f"[DELETED] 🗑️  {filepath} has been removed!")
                    del baseline[filepath]

    except KeyboardInterrupt:
        print("\n🛑 Monitoring stopped.")


if __name__ == "__main__":
    if not os.path.exists(BASELINE_FILE):
        print("No baseline found! Please run your Day 2 script first.")
    else:
        start_monitoring()