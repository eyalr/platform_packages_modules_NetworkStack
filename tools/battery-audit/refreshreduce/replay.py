#!/usr/bin/env python3
"""Replay DHCP lease timer transitions against pinned and working sources."""
import argparse
import hashlib
import re
from pathlib import Path
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
DHCP = "src/android/net/dhcp/DhcpClient.java"
PIN = "90107bba0292cf24cb9b6a49e5280a3a893e569afd1b315fc5c97f62619056e5"
DHCP_STATES = [
    "PacketRetransmittingState", "DhcpHaveLeaseState", "DhcpBoundState",
    "DhcpReacquiringState", "DhcpRenewingState", "DhcpRebindingBaseState",
    "DhcpRebindingState", "DhcpRefreshingAddressState",
]


def block(source, signature):
    start = re.search(r"(?m)^ *" + signature + r"[^\n]*\{", source).start()
    bracket = source.index("{", start)
    depth = 1
    for match in re.finditer("[{}]", source[bracket + 1:]):
        depth += 1 if match[0] == "{" else -1
        if depth == 0:
            return source[start:bracket + 2 + match.start()]
    raise ValueError(signature)


def production(dhcp):
    dhcp_parts = [block(dhcp, r"(?:abstract )?class " + state + r"\b")
                  for state in DHCP_STATES]
    dhcp_parts += [block(dhcp, r"private void scheduleLeaseTimers\("),
                   block(dhcp, r"public void setDhcpLeaseExpiry\(")]
    return "\n".join(dhcp_parts)


def read_arm(root, upstream, fork_ref, arm):
    if arm == "fork":
        data = subprocess.check_output(["git", "-C", root, "show", f"{fork_ref}:{DHCP}"])
    else:
        data = ((upstream if arm == "upstream" else root) / DHCP).read_bytes()
    if arm == "upstream" and hashlib.sha256(data).hexdigest() != PIN:
        raise ValueError(f"Unexpected upstream source for {DHCP}")
    return data.decode()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--networkstack", type=Path, default=HERE.parents[2])
    parser.add_argument("--upstream", type=Path, required=True)
    parser.add_argument("--fork-ref", default="61e7958")
    args = parser.parse_args()
    template = (HERE / "Replay.java.in").read_text()
    print("scenario,arm,time_ms,duration_ms,bytes,kind", flush=True)
    for arm in ("upstream", "fork", "candidate"):
        source = read_arm(args.networkstack, args.upstream, args.fork_ref, arm)
        java = template.replace("/* DHCP */", production(source))
        with tempfile.TemporaryDirectory(prefix="networkstack-refresh-") as tmp:
            path = Path(tmp) / "RefreshReplay.java"
            path.write_text(java)
            subprocess.run(["java", str(path), arm], check=True)


if __name__ == "__main__":
    main()
