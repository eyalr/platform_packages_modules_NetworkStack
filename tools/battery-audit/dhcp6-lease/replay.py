#!/usr/bin/env python3
"""Replay Android DHCPv6 client lease timers with a deterministic host scheduler."""

import argparse
import hashlib
from pathlib import Path
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
CLIENT = "src/android/net/dhcp6/Dhcp6Client.java"
UPSTREAM_SHA256 = "4e3433a530c18f8e199ccdd4f93e432999d61f4efcdcb359819be9d835f46f45"
FORK = "3461cef04852c760db81cf373c3a6996a401c97c"


def client_source(data):
    yield "package replay;\nimport replay.Dhcp6Packet.PrefixDelegation;\n"
    # The compatibility classes live alongside the complete production class in a host package.
    lines = data.decode().splitlines(keepends=True)
    for line in lines:
        if line.startswith(("package ", "import ")) and not line.startswith("import java."):
            continue
        if line == "import java.util.Random;\n":
            continue
        if line == "public class Dhcp6Client extends StateMachine {\n":
            yield line
            yield '    private static final String NAMESPACE_CONNECTIVITY = "connectivity";\n'
            yield "    private static final int IAID = 0;\n"
            yield "    private static final int RFC7421_PREFIX_LENGTH = 64;\n"
            continue
        yield line


def run(root, upstream):
    sources = {
        "upstream": (upstream / CLIENT).read_bytes(),
        "fork": subprocess.check_output(["git", "-C", root, "show", f"{FORK}:{CLIENT}"]),
        "candidate": (root / CLIENT).read_bytes(),
    }
    if hashlib.sha256(sources["upstream"]).hexdigest() != UPSTREAM_SHA256:
        raise ValueError("Unexpected Android17QPR2 Dhcp6Client.java")
    results = ["scenario,arm,time_ms,duration_ms,bytes,kind\n"]
    for arm, data in sources.items():
        with tempfile.TemporaryDirectory(prefix="dhcp6-lease-") as directory:
            host = Path(directory)
            (host / "Dhcp6Client.java").write_text("".join(client_source(data)))
            (host / "LeaseReplay.java").write_text((HERE / "LeaseReplay.java.in").read_text())
            subprocess.run(["javac", "-d", ".", "Dhcp6Client.java", "LeaseReplay.java"], cwd=host, check=True)
            results.append(subprocess.check_output(["java", "replay.LeaseReplay", arm], cwd=host,
                                                   text=True))
    return "".join(results)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--networkstack", type=Path, default=HERE.parents[2])
    parser.add_argument("--upstream", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    data = run(args.networkstack, args.upstream)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(data)


if __name__ == "__main__":
    main()
