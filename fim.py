import os
import hashlib
import json
import time
import requests
import socket
import smtplib
import pwd
from email.message import EmailMessage
from requests.auth import HTTPBasicAuth
from datetime import datetime
from dotenv import load_dotenv

load_dotenv()

SENDER_EMAIL = "sreevishnuv23@gmail.com"
RECEIVER_EMAIL = "sreevishnuvijayan956@gmail.com"

JIRA_URL = os.getenv("JIRA_SERVER_URL")
JIRA_EMAIL = os.getenv("JIRA_EMAIL")
JIRA_API_TOKEN = os.getenv("JIRA_API_TOKEN")
SENDER_PASSWORD = os.getenv("SENDER_PASSWORD")

PROJECT_KEY = "FP"
MONITORED_FOLDER = "./data"
BASELINE_FILE = "baseline.json"
LOG_FILE = "log.txt"
CHECK_INTERVAL = 10


def calculate_file_hash(filepath):
    sha256_hash = hashlib.sha256()
    try:
        with open(filepath, "rb") as f:
            for byte_block in iter(lambda: f.read(4096), b""):
                sha256_hash.update(byte_block)
        return sha256_hash.hexdigest()
    except FileNotFoundError:
        return None


def load_baseline():
    try:
        with open(BASELINE_FILE, "r") as f:
            return json.load(f)
    except FileNotFoundError:
        return {}


def send_email_alert(event_type, filepath, timestamp, priority_name):
    """Sends an email alert using Gmail SMTP."""
    msg = EmailMessage()

    # Email Subject
    msg['Subject'] = f"🚨 FIM Alert: {event_type} on {os.path.basename(filepath)}"
    msg['From'] = SENDER_EMAIL
    msg['To'] = RECEIVER_EMAIL


    body_content = f"""
    SECURITY ALERT: File Integrity Monitor
    --------------------------------------
    Event:    {event_type}
    Severity: {priority_name}
    File:     {filepath}
    Time:     {timestamp}
    Host:     {socket.gethostname()}

    Please investigate immediately.
    """
    msg.set_content(body_content)

    try:

        with smtplib.SMTP_SSL('smtp.gmail.com', 465) as smtp:
            smtp.login(SENDER_EMAIL, SENDER_PASSWORD)
            smtp.send_message(msg)
            print("📧 Email Alert Sent Successfully!")
    except Exception as e:
        print(f"❌ Failed to send email: {e}")


def send_jira_alert(event_type, filepath, timestamp):
    url = f"https://{JIRA_URL}/rest/api/3/issue"
    auth = HTTPBasicAuth(JIRA_EMAIL, JIRA_API_TOKEN)
    headers = {"Accept": "application/json", "Content-Type": "application/json"}


    if event_type == "MODIFIED":
        priority_name = "Highest"
        icon = "🔴"
    elif event_type == "DELETED":
        priority_name = "Medium"
        icon = "🟠"
    else:  # NEW_FILE
        priority_name = "Low"
        icon = "🟢"

    summary = f"{icon} [{event_type}] {os.path.basename(filepath)} - FIM Alert"

    hostname = socket.gethostname()
    ip_address = socket.gethostbyname(hostname)

    try:
        file_stat = os.stat(filepath)
        owner_name = pwd.getpwuid(file_stat.st_uid).pw_name
    except Exception:
        owner_name = "Unknown/Deleted"

    description_payload = {
        "type": "doc",
        "version": 1,
        "content": [
            {
                "type": "heading",
                "attrs": {"level": 2},
                "content": [{"type": "text", "text": "🚨 Security Incident Report"}]
            },
            {
                "type": "bulletList",
                "content": [
                    {"type": "listItem", "content": [{"type": "paragraph", "content": [
                        {"type": "text", "text": f"Event: {event_type} ({priority_name} Severity)"}]}]},
                    {"type": "listItem",
                     "content": [{"type": "paragraph", "content": [{"type": "text", "text": f"File: {filepath}"}]}]},
                    {"type": "listItem",
                     "content": [{"type": "paragraph", "content": [{"type": "text", "text": f"Owner: {owner_name}"}]}]},
                    {"type": "listItem", "content": [{"type": "paragraph", "content": [
                        {"type": "text", "text": f"Host: {hostname} ({ip_address})"}]}]},
                    {"type": "listItem",
                     "content": [{"type": "paragraph", "content": [{"type": "text", "text": f"Time: {timestamp}"}]}]}
                ]
            }
        ]
    }

    payload = json.dumps({
        "fields": {
            "project": {"key": PROJECT_KEY},
            "summary": summary,
            "description": description_payload,
            "issuetype": {"name": "Task"},
            "priority": {"name": priority_name},
            "labels": ["FIM_Bot", "Security", event_type]
        }
    })

    try:
        response = requests.post(url, data=payload, headers=headers, auth=auth)
        if response.status_code == 201:
            print(f"✅ Jira Ticket Created! (Key: {response.json().get('key')})")
        else:
            print(f"❌ Jira Failed: {response.status_code} - {response.text}")
    except Exception as e:
        print(f"❌ Connection Error: {e}")


    return priority_name


def log_alert(event_type, filepath):
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    print(f"[{timestamp}] [{event_type}] {filepath}")

    with open(LOG_FILE, "a") as f:
        f.write(f"[{timestamp}] [{event_type}] {filepath}\n")


    priority = send_jira_alert(event_type, filepath, timestamp)

    
    send_email_alert(event_type, filepath, timestamp, priority)


def start_monitoring():
    print(f"👀 Monitoring started on: {MONITORED_FOLDER}")
    print(f"🔗 Jira Integration: Enabled")
    print(f"📧 Email Alerts: Enabled ({SENDER_EMAIL})")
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
                    current_files_state[filepath] = calculate_file_hash(filepath)

            for filepath, current_hash in current_files_state.items():
                if filepath in baseline:
                    if current_hash != baseline[filepath]:
                        log_alert("MODIFIED", filepath)
                        baseline[filepath] = current_hash
                else:
                    log_alert("NEW_FILE", filepath)
                    baseline[filepath] = current_hash

            for filepath in list(baseline.keys()):
                if filepath not in current_files_state:
                    log_alert("DELETED", filepath)
                    del baseline[filepath]

    except KeyboardInterrupt:
        print("\n🛑 Monitoring stopped.")


if __name__ == "__main__":
    if not os.path.exists(BASELINE_FILE):
        print("No baseline found! Please run the baseline script first.")
    else:
        start_monitoring()