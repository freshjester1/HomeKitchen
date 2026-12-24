"""Check tracked files for accidental credential or local-data disclosure."""
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
patterns = {
    "Telegram token": rb"\b\d{7,12}:[A-Za-z0-9_-]{30,}\b",
    "Groq key": rb"\bgsk_[A-Za-z0-9]{20,}\b",
    "OpenRouter key": rb"\bsk-or-v1-[A-Za-z0-9_-]{20,}\b",
    "GitHub token": rb"\b(?:gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,})\b",
    "private key": rb"-----BEGIN (?:[A-Z]+ )*PRIVATE KEY-----",
    "credential assignment": rb"(?im)^(?:TELEGRAM_BOT_TOKEN|GROQ_API_KEY(?:_2)?|OPENROUTER_API_KEY(?:_2)?|CLOUDFLARE_API_TOKEN|CLOUDFLARE_ACCOUNT_ID)[ \t]*=[ \t]*[^\r\n\s]+",
}


def main():
    files = subprocess.check_output(["git", "ls-files", "-z"], cwd=ROOT).decode().split("\0")
    problems = []
    checked = 0
    for relative in filter(None, files):
        path = ROOT / relative
        if (path.name.startswith(".env") and path.name != ".env.example") or path.suffix.lower() in {".sqlite", ".sqlite3", ".db", ".key", ".pem", ".p12", ".zip", ".log"} or any(part in {"data", "backup", "backups", "__pycache__"} for part in Path(relative).parts):
            problems.append(f"Local/private file: {relative}")
            continue
        content = path.read_bytes()
        for label, pattern in patterns.items():
            if re.search(pattern, content):
                problems.append(f"{label}: {relative}")
        checked += 1
    if problems:
        raise SystemExit("\n".join(problems))
    print(f"Checked {checked} tracked files; no recognized credentials or local database files.")


if __name__ == "__main__":
    main()
