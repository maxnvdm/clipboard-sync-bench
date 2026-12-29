# Method

## Safety

- Use fake clipboard data only. Never test with real passwords or messages.
- Capture traffic only on devices, networks and accounts you own.
- **Do not commit raw captures, logs or app databases.** They can hold tokens, IP addresses and device names. `.gitignore` blocks common types, but check your changes yourself.
- Publish summaries with hostnames, addresses, serial numbers and account names removed.
- If a tool leaks data, reproduce it and report it privately to the maintainer. Do not open a public issue or pull request about it here first.
- Back up existing clipboard settings before installing a tool.

## Requirements

| Level | Requirement |
|---|---|
| Must | Instant sync of text and images between all devices |
| Must | Automatic capture, including Android in the background |
| Must | Self-hosted or direct between devices |
| Must | Works between networks; a VPN such as Tailscale is allowed |
| Bonus | Synced history: an item copied while another device is offline appears in its history after it reconnects |
| Bonus | Local history, search, pinned items, end-to-end encryption, password exclusion |

ADB grants and Shizuku are allowed on Android. Root is not. Memory has no pass mark, and third-party traffic is reported without failing the tool.

## Gate

About 30 minutes per tool. A failed must-have stops the full test, but the result is still recorded.

1. Install it on each platform.
2. Send a copy from Android with the app in the background, after the screen has been off.
3. Copy on Android from several apps, including the phone maker's own.
4. Sync text and an image in every direction.
5. Sync with the phone on mobile data.
6. Record permissions and ADB steps, then check they survive a reboot.
7. List every network destination.

## Benchmarks

Run one tool at a time with pinned versions. Repeat each scripted test at least five times and report the median and spread. Record a baseline with no clipboard manager running.

| Area | Test |
|---|---|
| Memory | Start, idle, after 100 and 1,000 text items, after images, then 8 hours idle |
| Window state | Memory with the window never opened, open, and closed again |
| CPU | CPU time while idle and during bursts |
| Speed | Round trip from device A to B and back, timed on A's clock, for small text, large text and a screenshot. B replies with a new unique value of the same type and size, because tools can suppress echoes; subtract the script's own delay. Record whether each run was direct or relayed |
| Reliability | 500 items: lost, duplicated, out of order. Recovery after sleep, reboot and network change |
| Synced history | Copy several text items and an image while another device is offline, reconnect after 5 minutes and after 1 hour, and count what reaches its history |
| Battery | Android use over a fixed period, against the baseline |
| Disk | Growth after the standard data set |
| Privacy | Copy a fake secret, then search logs, databases and server storage |

Count every process, including helpers, web views and the server. Use PSS on Linux and Android, and private working set on Windows. **Do not compare memory between operating systems**, because it is counted differently.

The 8-hour and battery tests may run once. Say so in the results.

## Traffic

Run this separately, because capture can change CPU and timing. Capture first launch and pairing, one hour idle, then scripted copies.

| Question | Measure |
|---|---|
| Efficiency | Total bytes sent / clipboard bytes, for 20 bytes of text, 100 KB of text and a 2 MB image |
| Chattiness | Packets per copy; idle bytes and wake-ups per hour |
| Waste | Repeated items, echoes to the sender, images sent before anyone pastes, base64 |
| Destinations | Sync, updates, analytics, crash reports, relay or unknown |
| Privacy | Fake secret as plain text, base64, hex and UTF-16; device names, app names, filenames |
| Protocol | Transport, TLS version, certificate checks, reconnect behaviour |

- **Linux:** one network namespace per app, captured with `tcpdump`.
- **Windows:** Wireshark plus a per-process connection log.
- **Android:** PCAPdroid, which needs no root. It uses the only VPN slot, so it cannot run alongside another VPN app.
- **VPNs:** capture on the tunnel interface. The physical interface shows only encrypted tunnel traffic.
- **Tailscale:** capture on `tailscale0`. On a direct connection the physical interface shows only WireGuard traffic, but Tailscale can also relay through DERP. Save `tailscale status` with each run and note whether it was direct or relayed.
- **Decryption:** try a local proxy where the app allows it. Where pinning blocks it, read the source.

Compare total bytes across all links as well as bytes per device, so server and P2P tools are treated fairly.

## Language and framework

The tools differ in features and design as well as language, so comparing them cannot show what a language costs. CrossPaste gives a closer comparison: run 2.x (Kotlin/JVM) and 3.0 (Rust) on the same machine with the same data. The UI toolkit changed too, so this tests the whole rewrite.

Where possible, split memory into app heap, shared libraries, graphics and cached images. Compare starting memory with growth per item.
