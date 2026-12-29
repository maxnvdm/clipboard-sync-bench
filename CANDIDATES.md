# Candidates

Checked on 2026-12-29 from each project's README, docs, source, releases and issues. These are the projects' claims, not test results. Corrections are welcome, with a link to the source.

| Tool | Why it is here | Main risk | Role |
|---|---|---|---|
| [ClipCascade](https://github.com/Sathvik-Rao/ClipCascade) + [CopyQ](https://github.com/hluk/CopyQ) | Self-hosted sync plus local desktop history | ClipCascade stores no history; none on Android with this pair | Baseline and contender |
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

## Feature table

Checked on 2026-12-29 against the versions in the first row. Source links are pinned to those releases. "None found" means a search of the source and docs turned up nothing, which is weaker than a statement from the project. "Unknown" means it could not be confirmed. Nothing here has been tested.

| | ClipCascade | CopyQ | SyncClipboard | UniClipboard | CrossPaste |
|---|---|---|---|---|---|
| **Version checked** | [3.5.1][cc-rel] | [17.0.0][cq-rel] | Desktop and server [3.3.6][sc-rel]; Android [1.1.9][sm-rel] | Desktop [2.8.1 build 1][uc-rel]; Android [3.8.0 build 264][ua-rel] | Desktop [3.0.0.3190][cp-rel]. Android: unknown; the [download page][cp-dl] gives no version |
| **Licence** | [GPL-3.0][cc-lic] | [GPL-3.0][cq-lic] | MIT ([desktop and server][sc-lic], [Android][sm-lic]) | [GPL-3.0][uc-lic] | Desktop [AGPL-3.0][cp-lic]; Android [closed source][cp-terms] |
| **Cost** | [Free][cc-cost], self-hosted or on a [community server][cc-host] | [Free download][cq-inst] | [Free, self-hosted][sc-srv]; no paid tier found | [Core features free][uc-faq]. Official relay: [100 MB a month free, then pay as you go][uc-price]; it can be self-hosted | [Desktop free][cp-dl]. Android is free with [ads][cp-terms], or [Pro by subscription][cp-pro] with a [one-hour trial][cp-trial]. Pro price: unknown; the [terms][cp-terms] refer to Google Play |
| **Content types** | [Text, images, files][cc-types] | [Text, HTML, images, custom formats][cq-types] | [Text, images, files, file groups][sc-types]; Android lists [text, images, single files][sm-types] | [Text, rich text, images, files, folders][uc-types] | [Text, colour, URL, HTML, RTF, images, files][cp-types]; [same on Android][cp-atypes] |
| **Local history** | No stored history found. The server's web page [lists items received while it is open][cc-mon]; [received files are held in memory][cc-files] until replaced | [Yes][cq-hist] | [Desktop][sc-hist], [off by default][sc-hoff], and [Android][sm-hist] | [Yes, on each device][uc-hist] | [Desktop][cp-hist] and [Android][cp-atypes] |
| **History sync** | None found; the server [relays to connected clients][cc-relay] | No; a tab can [mirror a folder][cq-sync] | Yes, with the [official server only][sc-start]; [off by default on desktop][sc-hoff]. On Android, short text is automatic; [long text, images and files are manual][sm-hist] | No full sync. After reconnecting: [the latest plain-text item][uc-catch], or, with Hybrid Relay, [the newest unexpired item][uc-relay]. Older unexpired items need a manual pull-down on the phone; items expire after 10 minutes by default | Desktop catches up on [at most the latest 50 items per device][cp-catch]. Android uses an [older catch-up method][cp-mob]; how well it works offline is unknown |
| **Android background capture** | [Yes][cc-adb]: [watches the system log][cc-log], then opens a brief overlay | [No Android app][cq-plat] | [Yes][sm-bg]: Shizuku, or an overlay that stops the on-screen keyboard from appearing | [Yes][uc-bg]: Shizuku, ADB events or timed polling | [Yes, Pro only][cp-acc]: accessibility service |
| **Android permissions for capture** | [`READ_LOGS` and display over other apps][cc-adb], by ADB or Shizuku. Log access must also be [allowed each time the service starts][cc-allow], so the README says to [keep start on reboot off][cc-boot]; capture does not resume by itself after a reboot | [No Android app][cq-plat] | [Shizuku, or overlay][sm-bg] (blocks the on-screen keyboard). Without root, Shizuku must be restarted after each reboot. [Battery exemption][sm-bat] advised | [Shizuku; or one ADB command plus overlay; or overlay alone][uc-bg]. Notification and battery exemption advised | [Accessibility][cp-acc]; [overlay, notification and battery exemption][cp-set] are also listed |
| **Storage location** | Settings in a [`DATA` file in the install folder][cc-data] (Windows, Linux); server accounts in [`./database`][cc-db] | Linux `~/.local/share/copyq`, Windows `%LOCALAPPDATA%\copyq` ([docs][cq-path]) | `SyncClipboard` in the [user's app data folder][sc-path]; server [`history.db`][sc-sdb] | Linux `~/.config/unic`, Windows `%AppData%\unic` ([docs][uc-path]) | Linux `~/.local/share/.crosspaste`, Windows `~\.crosspaste` ([source][cp-path]); Android [app sandbox][cp-mpriv] |
| **Encryption at rest** | No stored history. Desktop login data is [unprotected unless OS credential storage is on][cc-cred]; Android [encrypts it][cc-prot]. The server database is [AES-encrypted with a public default password][cc-db] | [Optional, off by default][cq-enc] | None found: plain SQLite on [desktop][sc-db], [Android][sm-db] and [server][sc-sdb] | None found: the history database [opens as plain SQLite][uc-db] | Desktop: none found, [plain SQLite][cp-db]. Android: unknown; the [policy][cp-mpriv] mentions only the sandbox |
| **Sync protocol** | [STOMP over WebSocket][cc-stomp] through the server, or [WebRTC P2P][cc-p2p] | [None][cq-net] | HTTP plus [SignalR][sc-sig] with the official server; [WebDAV or S3][sc-start] otherwise | [LAN direct, P2P over Tailcat, or HTTP relay][uc-route] | [HTTP and WebSocket between devices][cp-tls], [no server][cp-lan] |
| **Encryption in transit** | [TLS if the server URL is `https`][cc-ws], which needs a [reverse proxy][cc-proxy] | [No network sync][cq-net] | [Plain HTTP unless HTTPS is set up][sc-https] | Yes: P2P uses [Tailcat][uc-tail], which is [WireGuard][uc-wg] | [TLS 1.3 between 3.0 devices; can fall back to plain HTTP][cp-tls] with older ones. Android's TLS support: unknown, not in its [policy][cp-mpriv] |
| **End-to-end encryption** | [Yes][cc-e2e], [on by default][cc-def]; [AES-256-GCM][cc-aes] with a key from the login password | [No network sync][cq-net] | No: [the server can read content][sc-priv]; the maintainer called it [low priority][sc-e2e] | [Yes][uc-e2e], [including through the relay][uc-gcm] | [Yes][cp-lan] between paired 3.0 desktops, which use [mutual TLS][cp-tls] whatever the encrypted sync setting. That setting [only affects peers without TLS][cp-sec] and is [off by default][cp-off], so content sent to them goes over plain HTTP; whether that includes Android is unknown. Android's [Pro table][cp-pro] lists it as Pro only, while its [policy][cp-mpriv] makes no such distinction |
| **Telemetry** | None found. Checks [GitHub for updates][cc-upd]; P2P uses [Google's STUN server][cc-stun] by default | [None][cq-net] | None found. Checks [GitHub or Gitee for updates][sc-priv] | [On by default, can be turned off][uc-tel]; F-Droid build does not upload. Desktop [link previews are on by default][uc-prev] and contact the sites of copied links | Desktop: [policy][cp-priv] says no third-party SDKs. [Link previews][cp-og] are [on by default][cp-ogdef] and contact the sites of copied links. Checks [`oss.crosspaste.com` for updates][cp-upd], with `crosspaste.com` as fallback. Android: no analytics SDK listed, but [Google ads in the free tier][cp-mpriv] |
| **Wayland** | [Yes][cc-way]: `wl-paste --watch`, else 3-second polling. With XWayland present it uses the X11 path | [KDE, Sway, Hyprland and other wlroots natively; GNOME through a bundled extension][cq-way] | Yes, with [`wl-clipboard`][sc-way] if the default fails; [hotkeys need input device access][sc-key] | [Yes][uc-way]: GNOME, KDE, Sway, Niri | [KDE, Sway, Hyprland, COSMIC, niri; limited on GNOME][cp-way] |

## Open question

Does CrossPaste's Android app sync over Tailscale on mobile data? **Still unconfirmed**, but the desktop half is settled.

- **Desktop: yes, according to the maintainer.** Pairing by Tailscale address used to sync one way only. The maintainer [explained the cause and the fix][cp-5349], which shipped in [2.3.2][cp-232] and is [also in the 3.0 source][cp-30].
- **Android: no source confirms it.** In April 2026 the maintainer said Tailscale support would come in [a future version][cp-4131], and no later statement that it shipped was found. The docs now offer [manual pairing by IP address for devices on different subnets][cp-dev], so it may work. They do not mention VPNs or mobile data.
- **Mobile data alone will not work.** The maintainer says sync [only works over the LAN, which a cellular interface cannot reach][cp-4567]. Any route has to be through the VPN.
- **The source cannot settle it**, because the Android app is [closed source][cp-terms].

To settle it, use the gate in `METHOD.md`: update the desktop to 2.3.2 or later, turn Wi-Fi off on the phone, pair by Tailscale address, and copy in both directions. If only one direction works, enter the other device's Tailscale address by hand on the device that shows it as offline.

## Suggest a tool

Open an issue with a link. To be tested, a tool should sync between at least two of the three platforms and be self-hosted or connect devices directly.

<!-- Sources for the feature table and open question -->
[cc-rel]: https://github.com/Sathvik-Rao/ClipCascade/releases/tag/v3.5.1
[cc-lic]: https://github.com/Sathvik-Rao/ClipCascade/blob/6e30f765a6a56306149daf8ff36c05f81cd762dd/LICENSE
[cc-cost]: https://github.com/Sathvik-Rao/ClipCascade/blob/6e30f765a6a56306149daf8ff36c05f81cd762dd/README.md?plain=1#L274-L276
[cc-host]: https://github.com/Sathvik-Rao/ClipCascade/blob/6e30f765a6a56306149daf8ff36c05f81cd762dd/README.md?plain=1#L5
[cc-types]: https://github.com/Sathvik-Rao/ClipCascade/blob/6e30f765a6a56306149daf8ff36c05f81cd762dd/README.md?plain=1#L94-L128
[cc-files]: https://github.com/Sathvik-Rao/ClipCascade/blob/6e30f765a6a56306149daf8ff36c05f81cd762dd/README.md?plain=1#L1200
[cc-mon]: https://github.com/Sathvik-Rao/ClipCascade/blob/6e30f765a6a56306149daf8ff36c05f81cd762dd/README.md?plain=1#L1345
[cc-relay]: https://github.com/Sathvik-Rao/ClipCascade/blob/6e30f765a6a56306149daf8ff36c05f81cd762dd/ClipCascade_Server/ClipCascade_Backend/src/main/java/com/acme/clipcascade/service/P2SDeliveryService.java#L30-L58
[cc-adb]: https://github.com/Sathvik-Rao/ClipCascade/blob/6e30f765a6a56306149daf8ff36c05f81cd762dd/README.md?plain=1#L377-L401
[cc-allow]: https://github.com/Sathvik-Rao/ClipCascade/blob/6e30f765a6a56306149daf8ff36c05f81cd762dd/README.md?plain=1#L404-L406
[cc-boot]: https://github.com/Sathvik-Rao/ClipCascade/blob/6e30f765a6a56306149daf8ff36c05f81cd762dd/README.md?plain=1#L1166
[cc-log]: https://github.com/Sathvik-Rao/ClipCascade/blob/6e30f765a6a56306149daf8ff36c05f81cd762dd/ClipCascade_Mobile/src/android/app/src/main/java/com/clipcascade/ClipboardListenerModule.kt#L75-L105
[cc-data]: https://github.com/Sathvik-Rao/ClipCascade/blob/6e30f765a6a56306149daf8ff36c05f81cd762dd/README.md?plain=1#L1105-L1106
[cc-db]: https://github.com/Sathvik-Rao/ClipCascade/blob/6e30f765a6a56306149daf8ff36c05f81cd762dd/ClipCascade_Server/ClipCascade_Backend/src/main/resources/application.properties#L6-L9
[cc-cred]: https://github.com/Sathvik-Rao/ClipCascade/blob/6e30f765a6a56306149daf8ff36c05f81cd762dd/README.md?plain=1#L1157
[cc-prot]: https://github.com/Sathvik-Rao/ClipCascade/blob/6e30f765a6a56306149daf8ff36c05f81cd762dd/ClipCascade_Mobile/src/android/app/src/main/java/com/clipcascade/ProtectedStorage.kt#L12-L18
[cc-stomp]: https://github.com/Sathvik-Rao/ClipCascade/blob/6e30f765a6a56306149daf8ff36c05f81cd762dd/ClipCascade_Server/ClipCascade_Backend/src/main/java/com/acme/clipcascade/config/StompWebSocketConfig.java#L101-L120
[cc-p2p]: https://github.com/Sathvik-Rao/ClipCascade/blob/6e30f765a6a56306149daf8ff36c05f81cd762dd/ClipCascade_Desktop/src/p2p/p2p_manager.py#L456-L473
[cc-ws]: https://github.com/Sathvik-Rao/ClipCascade/blob/6e30f765a6a56306149daf8ff36c05f81cd762dd/ClipCascade_Desktop/src/core/config.py#L278-L281
[cc-proxy]: https://github.com/Sathvik-Rao/ClipCascade/blob/6e30f765a6a56306149daf8ff36c05f81cd762dd/README.md?plain=1#L216
[cc-def]: https://github.com/Sathvik-Rao/ClipCascade/blob/6e30f765a6a56306149daf8ff36c05f81cd762dd/README.md?plain=1#L1127
[cc-e2e]: https://github.com/Sathvik-Rao/ClipCascade/blob/6e30f765a6a56306149daf8ff36c05f81cd762dd/README.md?plain=1#L1174-L1190
[cc-aes]: https://github.com/Sathvik-Rao/ClipCascade/blob/6e30f765a6a56306149daf8ff36c05f81cd762dd/ClipCascade_Desktop/src/utils/cipher_manager.py#L10-L39
[cc-upd]: https://github.com/Sathvik-Rao/ClipCascade/blob/6e30f765a6a56306149daf8ff36c05f81cd762dd/README.md?plain=1#L1108
[cc-stun]: https://github.com/Sathvik-Rao/ClipCascade/blob/6e30f765a6a56306149daf8ff36c05f81cd762dd/ClipCascade_Server/ClipCascade_Backend/src/main/java/com/acme/clipcascade/config/ClipCascadeProperties.java#L252-L255
[cc-way]: https://github.com/Sathvik-Rao/ClipCascade/blob/6e30f765a6a56306149daf8ff36c05f81cd762dd/README.md?plain=1#L1224-L1226
[cq-rel]: https://github.com/hluk/CopyQ/releases/tag/v17.0.0
[cq-lic]: https://github.com/hluk/CopyQ/blob/d0c179f75c04974bfe801289ea6e58a1a49535fc/LICENSE
[cq-inst]: https://github.com/hluk/CopyQ/blob/d0c179f75c04974bfe801289ea6e58a1a49535fc/docs/installation.rst?plain=1#L4
[cq-types]: https://github.com/hluk/CopyQ/blob/d0c179f75c04974bfe801289ea6e58a1a49535fc/README.md?plain=1#L28
[cq-hist]: https://github.com/hluk/CopyQ/blob/d0c179f75c04974bfe801289ea6e58a1a49535fc/README.md?plain=1#L22-L29
[cq-sync]: https://github.com/hluk/CopyQ/blob/d0c179f75c04974bfe801289ea6e58a1a49535fc/docs/synchronize.rst?plain=1#L4-L5
[cq-plat]: https://github.com/hluk/CopyQ/blob/d0c179f75c04974bfe801289ea6e58a1a49535fc/README.md?plain=1#L27
[cq-path]: https://github.com/hluk/CopyQ/blob/d0c179f75c04974bfe801289ea6e58a1a49535fc/docs/backup.rst?plain=1#L28-L52
[cq-enc]: https://github.com/hluk/CopyQ/blob/d0c179f75c04974bfe801289ea6e58a1a49535fc/docs/password-protection.rst?plain=1#L14-L32
[cq-net]: https://github.com/hluk/CopyQ/blob/d0c179f75c04974bfe801289ea6e58a1a49535fc/docs/security.rst?plain=1#L28
[cq-way]: https://github.com/hluk/CopyQ/blob/d0c179f75c04974bfe801289ea6e58a1a49535fc/docs/known-issues.rst?plain=1#L86-L104
[sc-rel]: https://github.com/Jeric-X/SyncClipboard/releases/tag/v3.3.6
[sm-rel]: https://github.com/Jeric-X/syncclipboard-mobile/releases/tag/v1.1.9
[sc-lic]: https://github.com/Jeric-X/SyncClipboard/blob/14a3dd4bf9885652a7a4d28c0f7fb00416f539d7/LICENSE
[sm-lic]: https://github.com/Jeric-X/syncclipboard-mobile/blob/6cd27e9262681dba0c32e54e6f20f8e81cc76d38/LICENSE
[sc-srv]: https://syncclipboard.top/en/server/
[sc-types]: https://github.com/Jeric-X/SyncClipboard/blob/14a3dd4bf9885652a7a4d28c0f7fb00416f539d7/src/SyncClipboard.Shared/Profiles/ProfileType.cs#L3-L11
[sm-types]: https://github.com/Jeric-X/syncclipboard-mobile/blob/6cd27e9262681dba0c32e54e6f20f8e81cc76d38/README_EN.md?plain=1#L11-L15
[sc-hist]: https://syncclipboard.top/en/desktop/history
[sc-hoff]: https://github.com/Jeric-X/SyncClipboard/blob/14a3dd4bf9885652a7a4d28c0f7fb00416f539d7/src/SyncClipboard.Core/Models/UserConfigs/HistoryConfig.cs#L10-L11
[sm-hist]: https://syncclipboard.top/en/mobile/history#sync
[sc-start]: https://syncclipboard.top/en/getting-started#set-up-a-server
[sm-bg]: https://syncclipboard.top/en/mobile/sync#background-clipboard-access
[sm-bat]: https://syncclipboard.top/en/mobile/sync#background-task-reliability
[sc-path]: https://github.com/Jeric-X/SyncClipboard/blob/14a3dd4bf9885652a7a4d28c0f7fb00416f539d7/src/SyncClipboard.Core/Commons/Env.cs#L41-L47
[sc-db]: https://github.com/Jeric-X/SyncClipboard/blob/14a3dd4bf9885652a7a4d28c0f7fb00416f539d7/src/SyncClipboard.Core/Utilities/History/HistoryDbContext.cs#L10-L24
[sm-db]: https://github.com/Jeric-X/syncclipboard-mobile/blob/6cd27e9262681dba0c32e54e6f20f8e81cc76d38/src/storage/HistoryDatabase.ts#L27-L31
[sc-sdb]: https://github.com/Jeric-X/SyncClipboard/blob/14a3dd4bf9885652a7a4d28c0f7fb00416f539d7/src/SyncClipboard.Server.Core/Utilities/History/HistoryDbContext.cs#L19-L37
[sc-sig]: https://github.com/Jeric-X/SyncClipboard/blob/14a3dd4bf9885652a7a4d28c0f7fb00416f539d7/src/SyncClipboard.Core/RemoteServer/Adapter/OfficialServer/OfficialAdapter.cs#L95-L128
[sc-https]: https://syncclipboard.top/en/server/#server-configuration
[sc-priv]: https://syncclipboard.top/en/privacy
[sc-e2e]: https://github.com/Jeric-X/SyncClipboard/issues/64#issuecomment-2077114240
[sc-way]: https://syncclipboard.top/en/desktop/linux-clipboard-tools
[sc-key]: https://syncclipboard.top/en/desktop/linux-input-permissions
[uc-rel]: https://github.com/UniClipboard/UniClipboard/releases/tag/desktop%2Fv2.8.1-build.1
[ua-rel]: https://github.com/UniClipboard/UniClipboard/releases/tag/android%2Fv3.8.0-build.264
[uc-lic]: https://github.com/UniClipboard/UniClipboard/blob/4406d82e2a01e5eab45fab4ea343422c76b35cc5/LICENSE
[uc-faq]: https://github.com/UniClipboard/UniClipboard/blob/4406d82e2a01e5eab45fab4ea343422c76b35cc5/docs-site/content/docs/en/help/faq.mdx?plain=1#L6-L8
[uc-price]: https://cloud.uniclipboard.app/#pricing
[uc-types]: https://github.com/UniClipboard/UniClipboard/blob/4406d82e2a01e5eab45fab4ea343422c76b35cc5/README.md?plain=1#L74-L75
[uc-hist]: https://github.com/UniClipboard/UniClipboard/blob/4406d82e2a01e5eab45fab4ea343422c76b35cc5/docs-site/content/docs/en/core-features/history-and-search.mdx?plain=1#L6-L8
[uc-catch]: https://github.com/UniClipboard/UniClipboard/blob/4406d82e2a01e5eab45fab4ea343422c76b35cc5/docs-site/content/docs/en/core-features/sync.mdx?plain=1#L63-L68
[uc-relay]: https://github.com/UniClipboard/UniClipboard/blob/4406d82e2a01e5eab45fab4ea343422c76b35cc5/docs-site/content/docs/en/core-features/hybrid-relay.mdx?plain=1#L77-L82
[uc-bg]: https://github.com/UniClipboard/UniClipboard/blob/4406d82e2a01e5eab45fab4ea343422c76b35cc5/docs-site/content/docs/en/core-features/mobile.mdx?plain=1#L157-L176
[uc-path]: https://github.com/UniClipboard/UniClipboard/blob/4406d82e2a01e5eab45fab4ea343422c76b35cc5/docs-site/content/docs/en/reference/environment.mdx?plain=1#L53-L66
[uc-db]: https://github.com/UniClipboard/UniClipboard/blob/4406d82e2a01e5eab45fab4ea343422c76b35cc5/internal/store/store.go#L53-L63
[uc-route]: https://github.com/UniClipboard/UniClipboard/blob/4406d82e2a01e5eab45fab4ea343422c76b35cc5/docs-site/content/docs/en/core-features/hybrid-relay.mdx?plain=1#L67-L75
[uc-tail]: https://github.com/UniClipboard/UniClipboard/blob/4406d82e2a01e5eab45fab4ea343422c76b35cc5/go.mod#L31
[uc-wg]: https://github.com/tailscale/tailcat#readme
[uc-e2e]: https://github.com/UniClipboard/UniClipboard/blob/4406d82e2a01e5eab45fab4ea343422c76b35cc5/README.md?plain=1#L151
[uc-gcm]: https://github.com/UniClipboard/UniClipboard/blob/4406d82e2a01e5eab45fab4ea343422c76b35cc5/docs-site/content/docs/en/core-features/hybrid-relay.mdx?plain=1#L102
[uc-tel]: https://github.com/UniClipboard/UniClipboard/blob/4406d82e2a01e5eab45fab4ea343422c76b35cc5/docs-site/content/docs/en/reference/diagnostics.mdx?plain=1#L66-L79
[uc-prev]: https://github.com/UniClipboard/UniClipboard/blob/4406d82e2a01e5eab45fab4ea343422c76b35cc5/docs-site/content/docs/en/reference/configuration.mdx?plain=1#L249-L253
[uc-way]: https://github.com/UniClipboard/UniClipboard/blob/4406d82e2a01e5eab45fab4ea343422c76b35cc5/docs-site/content/docs/en/core-features/sync.mdx?plain=1#L86
[cp-rel]: https://github.com/CrossPaste/crosspaste-desktop/releases/tag/3.0.0.3190
[cp-dl]: https://crosspaste.com/en/download
[cp-lic]: https://github.com/CrossPaste/crosspaste-desktop/blob/429303fd734a6099365f57101ae11b335734837a/LICENSE
[cp-terms]: https://crosspaste.com/en/mobile-terms-of-use
[cp-pro]: https://crosspaste.com/en/mobile-tutorial/android-pro
[cp-trial]: https://github.com/CrossPaste/crosspaste-desktop/issues/5341#issuecomment-6844567338
[cp-types]: https://github.com/CrossPaste/crosspaste-desktop/blob/429303fd734a6099365f57101ae11b335734837a/README.md?plain=1#L66
[cp-atypes]: https://crosspaste.com/en/mobile-tutorial/android-pasteboard
[cp-hist]: https://github.com/CrossPaste/crosspaste-desktop/blob/429303fd734a6099365f57101ae11b335734837a/README.md?plain=1#L68-L71
[cp-catch]: https://github.com/CrossPaste/crosspaste-desktop/blob/429303fd734a6099365f57101ae11b335734837a/doc/en/PasteCatchUp.md?plain=1#L1-L5
[cp-mob]: https://github.com/CrossPaste/crosspaste-desktop/blob/429303fd734a6099365f57101ae11b335734837a/doc/en/PasteCatchUp.md?plain=1#L46-L51
[cp-acc]: https://crosspaste.com/en/mobile-tutorial/android-accessibility
[cp-set]: https://crosspaste.com/en/mobile-tutorial/android-settings
[cp-path]: https://github.com/CrossPaste/crosspaste-desktop/blob/429303fd734a6099365f57101ae11b335734837a/crates/crosspaste-app/src/paths.rs#L135-L143
[cp-db]: https://github.com/CrossPaste/crosspaste-desktop/blob/429303fd734a6099365f57101ae11b335734837a/crates/crosspaste-storage/src/database.rs#L27
[cp-mpriv]: https://crosspaste.com/en/mobile-privacy-policy
[cp-priv]: https://crosspaste.com/en/privacy-policy
[cp-tls]: https://github.com/CrossPaste/crosspaste-desktop/blob/429303fd734a6099365f57101ae11b335734837a/CHANGELOG.md?plain=1#L20-L35
[cp-lan]: https://github.com/CrossPaste/crosspaste-desktop/blob/429303fd734a6099365f57101ae11b335734837a/README.md?plain=1#L67-L68
[cp-off]: https://github.com/CrossPaste/crosspaste-desktop/blob/429303fd734a6099365f57101ae11b335734837a/crates/crosspaste-app/src/config.rs#L292
[cp-sec]: https://github.com/CrossPaste/crosspaste-desktop/blob/429303fd734a6099365f57101ae11b335734837a/crates/crosspaste-app/src/net/client_api/push.rs#L228-L233
[cp-og]: https://github.com/CrossPaste/crosspaste-desktop/blob/429303fd734a6099365f57101ae11b335734837a/crates/crosspaste-app/src/rendering/open_graph_service.rs#L1-L15
[cp-ogdef]: https://github.com/CrossPaste/crosspaste-desktop/blob/429303fd734a6099365f57101ae11b335734837a/crates/crosspaste-app/src/config.rs#L274
[cp-upd]: https://github.com/CrossPaste/crosspaste-desktop/blob/429303fd734a6099365f57101ae11b335734837a/crates/crosspaste-ui-core/src/updates.rs#L13-L15
[cp-way]: https://github.com/CrossPaste/crosspaste-desktop/blob/429303fd734a6099365f57101ae11b335734837a/doc/en/FQA.md?plain=1#L36-L44
[cp-5349]: https://github.com/CrossPaste/crosspaste-desktop/issues/5349#issuecomment-7235885161
[cp-232]: https://github.com/CrossPaste/crosspaste-desktop/releases/tag/2.3.2.2845
[cp-30]: https://github.com/CrossPaste/crosspaste-desktop/blob/429303fd734a6099365f57101ae11b335734837a/crates/crosspaste-app/src/sync/sync_manager/policy.rs#L53-L75
[cp-4131]: https://github.com/CrossPaste/crosspaste-desktop/issues/4131#issuecomment-4206301889
[cp-dev]: https://crosspaste.com/en/mobile-tutorial/android-devices
[cp-4567]: https://github.com/CrossPaste/crosspaste-desktop/issues/4567#issuecomment-4715645729
