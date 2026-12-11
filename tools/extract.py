"""Extract code from a DeepSeek reply file into project files.

Usage (single file):
    python3 extract.py <reply_file> <target_path>
  Takes the first fenced code block and writes it to target_path.

Usage (multi file):
    python3 extract.py <reply_file> --multi
  Reply must contain sections like '### FILE: relative/path.py'
  followed by a fenced code block; each block is written to its
  path relative to the kasir-stok project root.

The chat.py helper prints a {"usage": ...} JSON line after the reply;
that line is ignored here (usage is logged separately by call.sh).
"""
import re
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent


def clean(text):
    lines = [ln for ln in text.splitlines()
             if not ln.strip().startswith('{"usage"')]
    return "\n".join(lines)


def fence_body(body):
    m = re.search(r"```(?:\w+)?\n(.*?)```", body, flags=re.S)
    return m.group(1) if m else None


def main():
    reply_file = Path(sys.argv[1])
    text = clean(reply_file.read_text(encoding="utf-8"))
    if "--multi" in sys.argv:
        parts = re.split(r"^#{1,3}\s*FILE:\s*(.+?)\s*$", text, flags=re.M)
        if len(parts) < 3:
            raise SystemExit("extract: no FILE markers found")
        for i in range(1, len(parts), 2):
            rel = parts[i].strip().strip("`")
            code = fence_body(parts[i + 1])
            if code is None:
                raise SystemExit(f"extract: no code fence after FILE: {rel}")
            target = BASE / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(code, encoding="utf-8")
            print(f"wrote {target} ({len(code)} chars)")
    else:
        target = Path(sys.argv[2])
        code = fence_body(text)
        if code is None:
            raise SystemExit("extract: no code fence found in reply")
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(code, encoding="utf-8")
        print(f"wrote {target} ({len(code)} chars)")


if __name__ == "__main__":
    main()
