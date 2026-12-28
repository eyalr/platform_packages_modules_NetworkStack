#!/usr/bin/env python3
"""Run the Android NetworkMonitor bandwidth worker and state in a host fixture."""

import argparse
import hashlib
from pathlib import Path
import re
import subprocess
import tempfile


HERE = Path(__file__).resolve().parent
MONITOR = "src/com/android/server/connectivity/NetworkMonitor.java"
UPSTREAM_REVISION = "86761b27ac465267c08ad1d722651890ea6a6bc4"
UPSTREAM_SHA256 = "d1130577c94528198b4d5ccb757fd9e4757bea7a53733fad1afef4ea539f1401"


def read_source(root, upstream, fork_ref, arm):
    if arm == "fork":
        return subprocess.check_output(["git", "-C", root, "show", f"{fork_ref}:{MONITOR}"]).decode()
    source = ((upstream if arm == "upstream" else root) / MONITOR).read_bytes()
    if arm == "upstream" and hashlib.sha256(source).hexdigest() != UPSTREAM_SHA256:
        raise ValueError(f"{MONITOR} does not match upstream {UPSTREAM_REVISION}")
    return source.decode()


def extract_bandwidth(source):
    # These two nested classes are adjacent in each reviewed revision.
    start = source.index("    private final class EvaluatingBandwidthThread extends Thread")
    end = source.index("    // Limits the list of IP addresses", start)
    production = source[start:end]
    for name in ("CMD_EVALUATE_BANDWIDTH", "CMD_BANDWIDTH_CHECK_COMPLETE",
                 "CMD_BANDWIDTH_CHECK_TIMEOUT", "INITIAL_REEVALUATE_DELAY_MS"):
        declaration = re.search(rf"(?m)^    (?:private )?static final int {name} = \d+;$", source)
        if declaration is None:
            raise ValueError(f"Cannot extract {name} from {MONITOR}")
        production += "\n" + declaration[0]
    return production


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--networkstack", type=Path, default=HERE.parents[2])
    parser.add_argument("--upstream", type=Path, required=True)
    parser.add_argument("--fork-ref", default="3461cef04852c760db81cf373c3a6996a401c97c")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()

    template = (HERE / "Replay.java.in").read_text()
    events = ["scenario,arm,time_ms,duration_ms,bytes,kind\n"]
    for arm in ("upstream", "fork", "candidate"):
        source = read_source(args.networkstack, args.upstream, args.fork_ref, arm)
        java = template.replace("/* NETWORK MONITOR */", extract_bandwidth(source))
        with tempfile.TemporaryDirectory(prefix="networkstack-bandwidth-") as temp:
            entry = Path(temp) / "BandwidthReplay.java"
            entry.write_text(java)
            events.append(subprocess.check_output(["java", str(entry), arm], text=True))

    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text("".join(events))


if __name__ == "__main__":
    main()
