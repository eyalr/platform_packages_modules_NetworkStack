# DHCPv4 lease alarm replay

Run with Python 3 and JDK 21 from the workspace containing the fork and upstream checkout.

```sh
python3 ns/tools/battery-audit/refreshreduce/replay.py \
  --upstream ns-upstream --fork-ref 61e7958 > events.csv
```

The upstream source comes from the Android 17 QPR2 snapshot pinned at `86761b2`. The replay checks its SHA-256 digest, reads the existing fork from Git, and uses the working files as the candidate. It runs production DHCP lease state classes and timer methods against a simulated device clock, handler, and alarms.

| Scenario | Link | Upstream and fork | Candidate |
| --- | --- | --- | --- |
| `dhcp-roam-pending` | Wi-Fi | 7 DHCPREQUESTs, 8 alarm deliveries | Same 7 requests and lease deadlines, 6 alarm deliveries |
| `dhcp-roam-infinite` | Wi-Fi | 4 DHCPREQUESTs, 4 alarm deliveries, provisioning lost at old expiry | 1 DHCPREQUEST, 0 alarm deliveries, infinite lease stays valid |
| `dhcp-normal-expiry` | Wi-Fi | 3 DHCPREQUESTs, 4 alarm deliveries, finite lease expires | Same requests, alarm deliveries, and expiry |

In the DHCP fixtures, a 240-second lease starts fully configured. The in-progress refresh case places a roam before T1 and the finite ACK after T2. The infinite lease case delivers its ACK before old T1. The normal expiry case exercises unicast renewal, broadcast rebind, and loss of the finite lease at its original deadline. The host model checks useful packet counts, exact rescheduled deadlines, and provisioning failure where applicable. It also injects a delivered old expiry event after the candidate installs an infinite lease.

The CSV records fixture alarm deliveries and DHCP requests with millisecond offsets. DHCP bytes use a representative 300-byte payload. Durations are one-millisecond fixture marks. Physical packet counts, wakeups, packet timings, and energy require device measurements.

Android regression coverage is in `IpClientIntegrationTestCommon#testDhcpRoamingCancelsSupersededLeaseAlarms`. Device tests require an Android build and test target.
