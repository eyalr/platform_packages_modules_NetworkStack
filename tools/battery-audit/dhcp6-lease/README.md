# DHCPv6 lease timer replay

Run with Python 3 and a JDK 17 or newer from the workspace containing the NetworkStack checkout and
the Android17QPR2 export.

```sh
python3 ns/tools/battery-audit/dhcp6-lease/replay.py \
  --upstream ns-upstream --output source-eval/link/events.csv
```

The runner verifies the upstream Dhcp6Client source hash from
`86761b27ac465267c08ad1d722651890ea6a6bc4`, reads fork
`3461cef04852c760db81cf373c3a6996a401c97c` from Git, and compiles each complete Dhcp6Client with
host substitutes for Android APIs, time, alarms, message delivery, packet encoders, and sockets.
The framework alarm substitute models synchronous handler dispatch and cancellation of a pending
callback. All cases use the same seeded jitter. Network rows come from transmit calls and injected
replies, plus identical surrounding application traffic in the active-renewal case. The modeled
lengths cover IPv6, UDP, and a single-prefix DHCP message. Radio airtime, actual socket writes,
and platform wakeups require a device.

| Case | Upstream and fork | Candidate |
| --- | --- | --- |
| Active renewal | Old T2 triggers Rebind during the new lease's Renew | Same |
| Bound after replacement skips both automatic exchanges | Old T2 fires while Bound and produces no traffic | Old T2 is cancelled |
| Current lease control | A mismatched transaction is ignored. The current T2 fires, and a subsequent lease expires and rediscovers | Same |
| Stop and restart control | Stop clears the old timer. A simulated stale callback produces no traffic. The new session renews and rebinds | Same |
| Default timers and explicit rebind control | Zero server T1/T2 selects client defaults. IpClient can request a Rebind while Bound | Same |
| Rebind-only server control | The server responds only to Rebind in the second renewal exchange and grants a third lease | Same |

The candidate removes one scheduled alarm delivery with equal network traffic and lease outcomes
when the replacement skips both automatic exchanges. The candidate preserves existing behavior
when the replacement will attempt Renew, including on servers that subsequently answer only to
Rebind. The active-renewal control also rejects an older transaction's delayed Reply.

The Android signature integration regression captures both alarms, injects a real valid replacement
Reply using the DHCPv6 test network, and delivers the old callback after successful cancellation.
It requires an Android build and a test device.
