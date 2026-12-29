# Candidates

Checked on 2026-12-29 from each project's README, docs, source, releases and issues. These are the projects' claims, not test results. Corrections are welcome, with a link to the source.

| Tool | Why it is here | Main risk | Role |
|---|---|---|---|
| [ClipCascade](https://github.com/Sathvik-Rao/ClipCascade) + [CopyQ](https://github.com/hluk/CopyQ) | Self-hosted sync plus local desktop history | No history found in ClipCascade; none on Android with this pair | Baseline and contender |
| [SyncClipboard](https://github.com/Jeric-X/SyncClipboard) | History sync with its official server; Android background sync | No end-to-end encryption found, and the maintainer called it [low priority](https://github.com/Jeric-X/SyncClipboard/issues/64) in 2024; use HTTPS or Tailscale | Full test |
| [UniClipboard](https://github.com/UniClipboard/UniClipboard) | Local history, encrypted P2P sync | Changes quickly; Android background setup may need Shizuku. By default, P2P connections start through Tailscale's free, rate-limited [DERP relays](https://github.com/tailscale/tailcat#readme) and [can stay on them](https://github.com/UniClipboard/UniClipboard/blob/main/docs-site/content/docs/en/core-features/sync.mdx) if no direct path works. Without Hybrid Relay, reconnecting recovers only the latest plain-text item; the official relay keeps items for [10 minutes by default](https://github.com/UniClipboard/UniClipboard/blob/main/docs-site/content/docs/en/core-features/hybrid-relay.mdx). Diagnostics are on by default, except in the F-Droid build | Full test |
| [CrossPaste](https://github.com/CrossPaste/crosspaste-desktop) | History and sync; recent rewrite in Rust | Background capture on Android is a [paid Pro feature](https://crosspaste.com/en/mobile-tutorial/android-accessibility), so the free app cannot meet the automatic capture requirement. Its [Pro table](https://crosspaste.com/en/mobile-tutorial/android-pro) also lists multi-device connection, end-to-end encryption and unlimited sync as Pro only. An [open report](https://github.com/CrossPaste/crosspaste-desktop/issues/5341) on a Galaxy S24 says Android sends only when the app is opened; the maintainer suspects the device is not on Pro, but says some Samsung apps never trigger the capture. Desktop pairs by address [over Tailscale](https://github.com/CrossPaste/crosspaste-desktop/blob/main/doc/en/CLI.md); Android is unconfirmed | Gate on the one-hour Pro trial. If it passes, run the full test on a paid month or stop at the gate |

**Not tested:** [Clipman](https://github.com/OnjLouis/Clipman) (encrypted, self-hosted history sync, but its [Android app](https://github.com/OnjLouis/Clipman/blob/main/ClipmanAndroid/README.md) is foreground-only, so it fails automatic capture), KDE Connect (no synced history), Ditto and cliphist (one platform each).

**Baselines:** Win+V on Windows and the phone keyboard's own clipboard on Android.

## Implementation

| Tool | Desktop | Android | Server |
|---|---|---|---|
| ClipCascade | Python | React Native | Java |
| SyncClipboard | C#/.NET (Avalonia, WinUI) | React Native ([separate repo](https://github.com/Jeric-X/syncclipboard-mobile)) | C#/.NET |
| UniClipboard | Go, native UI | React Native (Expo) with a Go engine | Optional Hybrid Relay, which can be self-hosted |
| CrossPaste 3.0 | Rust core; GTK4 in Rust on Linux, C#/WinUI on Windows | Kotlin | None |
| Clipman (not tested) | C# on Windows; Python/GTK4 with a Go backend on Linux | Kotlin | Python |
| CopyQ | C++/Qt | None | None |

## Open question

Does CrossPaste's Android app sync over Tailscale on mobile data? An [April 2026 issue](https://github.com/CrossPaste/crosspaste-desktop/issues/4131) says it needed Wi-Fi, and the maintainer replied that Tailscale support would come in a future version. The Android docs now describe [pairing by IP address](https://crosspaste.com/en/mobile-tutorial/android-devices), so it may work.

## Suggest a tool

Open an issue with a link. To be tested, a tool should sync between at least two of the three platforms and be self-hosted or connect devices directly.
