"""Record the committed revision and exact firmware inputs used for a build."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[1]


def receipt(*, working_tree=False):
    def git(*args):
        return subprocess.check_output(["git", *args], cwd=ROOT)
    if not working_tree:
        git("diff", "--quiet", "HEAD", "--", "firmware")
    paths = git("ls-files", "-z", "--cached", "--others", "--exclude-standard",
                "--", "firmware").decode().split("\0")
    paths = sorted({path for path in paths if path})
    if not working_tree and any(git("ls-files", "--others", "--exclude-standard",
                                    "--", "firmware")):
        raise SystemExit("Untracked firmware inputs. Use --working-tree for a local build.")
    result = {
        "commit": git("rev-parse", "HEAD").decode().strip(),
        "sources": {path: hashlib.sha256((ROOT / path).read_bytes()).hexdigest()
                    for path in paths if (ROOT / path).is_file()},
    }
    if working_tree:
        result["working_tree"] = True
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--working-tree", action="store_true")
    print(json.dumps(receipt(working_tree=parser.parse_args().working_tree), indent=2))
