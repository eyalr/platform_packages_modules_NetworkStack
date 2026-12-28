# NetworkMonitor bandwidth download replay

Run from the workspace that contains both NetworkStack checkouts, using Python 3 and JDK 21.

```sh
python3 ns/tools/battery-audit/bandwidth/replay.py \
  --upstream ns-upstream --output source-eval/validation/events.csv
```

The replay executes the bandwidth worker and state classes from the Android 17 QPR2 source snapshot at `86761b27ac465267c08ad1d722651890ea6a6bc4`, the existing fork at `3461cef04852c760db81cf373c3a6996a401c97c`, and the working tree. It checks the upstream source digest. A virtual handler, thread scheduler, clock, and connection drive the relevant interleavings.

| Wi-Fi scenario | Upstream and fork | Candidate |
| --- | --- | --- |
| Old timeout posted after forced revalidation exits the first bandwidth check | The old timeout interrupts the replacement download after 1,000 bytes. A retry downloads the full 2,000-byte fixture. Two GETs, final validation at 1,280 ms. | The old timeout is ignored. The replacement downloads the full 2,000-byte fixture on the first GET. Final validation at 1,200 ms. |
| Old connection setup finishes after revalidation | The interrupted worker calls `getInputStream()`. The fixture models this as an additional GET with no consumed body. The replacement completes at 330 ms. | The interrupted worker stops after connection setup. The replacement completes at 330 ms. |
| Current download times out | A second GET completes the bandwidth check at 1,180 ms. | Same. |
| Healthy download | One GET and normal completion. | Same. |
| Ordinary download I/O failure | One GET attempt and the existing fail-open validation. | Same. |

The CSV uses a representative 128 bytes per GET and counts fixture bytes consumed by the caller. Each matched run includes the same surrounding traffic and timing. Handler deliveries and fixture read timing are synthetic. The GET count describes application-level work, and the ledger provides modeled input for comparing scenarios. Physical packet counts, retransmissions, socket cancellation behavior, radio promotions, and device energy require device measurements. The bandwidth check is limited to configured, unmetered Wi-Fi, so the scenario names start with `wifi_`.

Android regression tests in `NetworkMonitorTest` cover a connection setup superseded by forced revalidation and recovery from a current timeout. They require an Android test environment.
