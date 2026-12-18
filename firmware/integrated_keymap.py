"""Give each encoder its own rotation accumulator while preserving layer behavior."""
import argparse
from pathlib import Path
import re


def integrated_keymap(source):
    result, count = re.subn(r"(sensor-bindings\s*=\s*)<([^<>]+)>;",
                            r"\1<\2>, <\2>;", source)
    if count != 4:
        raise ValueError(f"Expected one legacy encoder binding per layer (four), found {count}")
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("target", type=Path)
    args = parser.parse_args()
    args.target.write_text(integrated_keymap(args.source.read_text()))
