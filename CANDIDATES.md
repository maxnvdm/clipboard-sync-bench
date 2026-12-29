# Candidates

Checked on 2026-12-29 from each project's README, releases, file list and issues. These are the projects' claims, not test results. Corrections are welcome, with a link to the source.

| Tool | Why it is here | Still unknown or at risk | Plan |
|---|---|---|---|
| [ClipCascade](https://github.com/Sathvik-Rao/ClipCascade) + [CopyQ](https://github.com/hluk/CopyQ) | Self-hosted sync plus local desktop history | No history feature found in ClipCascade's README | Baseline and contender |
| [SyncClipboard](https://github.com/Jeric-X/SyncClipboard) | Syncs history with its official server | Is it end-to-end encrypted? | Full test |
| [UniClipboard](https://github.com/UniClipboard/UniClipboard) | Local history and encrypted P2P sync | What Android background capture needs | Full test |
| [Clipman](https://github.com/OnjLouis/Clipman) | Encrypted, self-hosted history sync | Android background capture and image sync | Gate, then decide |
| [CrossPaste](https://github.com/CrossPaste/crosspaste-desktop) | History and sync; desktop app rewritten in Rust for 3.0 | LAN-only; [open report](https://github.com/CrossPaste/crosspaste-desktop/issues/5341) about Android sending in the background | Gate, then decide |

## Implementation

| Tool | Desktop | Android | Server |
|---|---|---|---|
| ClipCascade | Python | React Native | Java |
| SyncClipboard | C#/.NET (Avalonia, WinUI) | React Native | C#/.NET |
| UniClipboard | Go, native UI | React Native (Expo) with a Go engine | Optional relay |
| CrossPaste 3.0 | Rust, GTK4 or WinUI | Unknown | None |
| Clipman | C# on Windows, Go backend on Linux | Native Gradle app | Unknown |
| CopyQ | C++/Qt | None | None |

## Suggest a tool

Open an issue with a link. To be tested, a tool should sync between at least two of the three platforms and be self-hosted or connect devices directly.
