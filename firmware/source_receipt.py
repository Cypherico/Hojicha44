"""Record the committed revision and exact firmware inputs used for a build."""
import hashlib
import json
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[1]


def receipt():
    def git(*args):
        return subprocess.check_output(["git", *args], cwd=ROOT)
    git("diff", "--quiet", "HEAD", "--", "firmware")
    paths = git("ls-files", "-z", "--", "firmware").decode().split("\0")
    return {
        "commit": git("rev-parse", "HEAD").decode().strip(),
        "sources": {path: hashlib.sha256((ROOT / path).read_bytes()).hexdigest()
                    for path in paths if path},
    }


if __name__ == "__main__":
    print(json.dumps(receipt(), indent=2))
