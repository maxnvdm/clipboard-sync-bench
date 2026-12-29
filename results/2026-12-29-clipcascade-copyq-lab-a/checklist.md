# Checklist: ClipCascade with CopyQ

Steps for the [gate](../../METHOD.md#gate). They were written from each project's docs and source, and **have not been tried**. If a step is wrong, note it under "What broke". Setup takes extra time on top of the 30 minutes for the checks.

- **Fake data only.** The test account and everything copied must be made up. While a test client runs, everything you copy is sent, so do not copy anything real.
- **Everything goes in `csb-test`,** a folder in your home folder on each computer, so it is easy to remove.
- `<server>` means the server's Tailscale address. Do not write the real one in this repo.

## 1. Before you start

- [ ] Every device is on Tailscale and can reach the others.
- [ ] Note which clipboard managers are running and start by themselves, on each device. Keep this list outside the repo.
- [ ] Quit them all, including Win+V history if you use it. Two managers at once would spoil the test.
- [ ] **If you already use ClipCascade:** quit it on the computers. On Android the test needs the same app, so note your server address and settings first. You will have to log in again afterwards. Never point the test at your real server.
- [ ] Fill in the device table in `environment.md`.
- [ ] Install what the steps need, and note what was new: Docker and `tcpdump` on the server, `adb` on the Linux machine (`sudo apt install tcpdump adb` on Debian or Ubuntu), and PCAPdroid on the phone.

## 2. Test server

On a machine with Docker and Tailscale. The port is open only on the Tailscale address.

```bash
docker run -d --name clipcascade-test \
  -p "$(tailscale ip -4):18080:8080" \
  -v clipcascade-test:/database \
  sathvikrao/clipcascade@sha256:6473a2c6be5e61c4e0b5bce53b615f5d0acb619c8482bfaf1bcde90038187ff3
curl "http://$(tailscale ip -4):18080/health"   # should say OK
```

- [ ] Open `http://<server>:18080` and log in with the [default account][cc-admin], `admin` and `admin123`.
- [ ] **Change the password straight away** to a new one you use nowhere else.
- [ ] Close the page. It [lists clipboard items while it is open][cc-mon].

The server accepts messages up to [1 MiB by default][cc-size]. The test images below are small enough. This connection is plain HTTP inside Tailscale; clipboard content is also end-to-end encrypted by default.

## 3. Test images

Run on Linux, then copy the folder to Windows and Android. Each sender has its own colour, so you can see where an image came from.

```bash
mkdir -p ~/csb-test/images && cd ~/csb-test/images && python3 - <<'PY'
import random, struct, zlib
def chunk(kind, data):
    return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))
size = 256
for number, name in enumerate(("linux-red", "windows-green", "android-blue")):
    rng, rows = random.Random(name), b""
    for _ in range(size):
        rows += b"\0" + bytes(
            rng.randrange(180, 256) if band == number else rng.randrange(0, 90)
            for _ in range(size) for band in range(3)
        )
    with open(f"{name}.png", "wb") as file:
        file.write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", size, size, 8, 2, 0, 0, 0))
                   + chunk(b"IDAT", zlib.compress(rows)) + chunk(b"IEND", b""))
PY
ls -l
```

## 4. Install

Get ClipCascade from its [3.5.1 release][cc-rel] and CopyQ from its [17.0.0 release][cq-rel]. Check each file with `sha256sum <file>`, or `Get-FileHash <file>` in PowerShell:

| File | SHA-256 |
|---|---|
| `ClipCascade_Linux.zip` | `28291ebf340c09ec19fae6a82c482c6ea251ccdb66323c05b89a8b026bcfec4d` |
| `ClipCascade.exe` | `c94631c7c7b56fca56a3a13d0d3dc5c18dedc7299e9ba80c3230f2713d6d2974` |
| `ClipCascade.apk` | `bd130523a27bde352627204e36f10b19515cc90c0f53a656a5cef7ae17ada734` |
| `CopyQ-17.0.0-x86_64.AppImage` | `b63fb78eed3300af61ce2db7bf537bf12160ef86c7122147fc1c3cceb826c0d1` |
| `copyq-17.0.0.zip` (Windows, portable) | `1601e47339d4eda19b6f4890a00cbbe7fd00a7e5d5c3b613b9b2c8d3eeb04d19` |

Log in to ClipCascade on every device with `http://<server>:18080` and the test account. Leave encryption on, which is the default.

### Linux

- [ ] Install the system packages from the [ClipCascade docs][cc-linux]. Note which ones were new, so you can remove them.
- [ ] Start ClipCascade. The virtual environment is our change: the docs use `sudo pip3`.

```bash
cd ~/csb-test && python3 -m zipfile -e ClipCascade_Linux.zip . && cd ClipCascade
python3 -m venv --system-site-packages .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python main.py
```

- [ ] In another terminal, start CopyQ with its own folders. **Do not start 17.0.0 without them if you already use CopyQ:** it [moves older data][cq-backup] the first time it runs.

```bash
cd ~/csb-test && chmod +x CopyQ-17.0.0-x86_64.AppImage
XDG_CONFIG_HOME=~/csb-test/copyq/config XDG_DATA_HOME=~/csb-test/copyq/data \
XDG_STATE_HOME=~/csb-test/copyq/state ./CopyQ-17.0.0-x86_64.AppImage --session=csbtest
```

- [ ] Note the session type: `echo $XDG_SESSION_TYPE $XDG_CURRENT_DESKTOP`

### Windows

- [ ] Put `ClipCascade.exe` in its own folder inside `csb-test` and run it. Unlike the `.msi`, it adds no startup entry.
- [ ] Unzip the portable CopyQ into `csb-test`. In its folder, run `.\copyq.exe --session=csbtest`.
- [ ] Note any security warnings.

### Android

Turn on USB debugging and connect the phone to the Linux machine. The permission commands are from the [ClipCascade docs][cc-adb].

```bash
cd ~/csb-test
adb -d install ClipCascade.apk
adb -d push images /sdcard/Download/csb-test
adb -d shell pm grant com.clipcascade android.permission.READ_LOGS
adb -d shell appops set com.clipcascade SYSTEM_ALERT_WINDOW allow
adb -d shell am force-stop com.clipcascade
```

- [ ] Open the app, log in, tap **Start**, and tap **Allow** when asked about logs.
- [ ] Leave "Start on device restart" off, as the [docs advise][cc-boot].
- [ ] Allow notifications and turn off battery limits for the app. Note both.

**Record:** "Installs on each platform", and every step and permission in `notes.md`.

## 5. Sync in every direction

Use a new text each time, because tools can ignore repeats. Paste on the other two devices to check.

- [ ] **Linux:** copy `csb-test linux 1`, then the red image.
  - X11: `xclip -selection clipboard -t image/png -i ~/csb-test/images/linux-red.png`
  - Wayland: `wl-copy --type image/png < ~/csb-test/images/linux-red.png`
- [ ] **Windows:** copy `csb-test windows 1`, then open the green image in Paint, select all and copy.
- [ ] **Android:** copy `csb-test android 1`, then the blue image from an app with a "copy image" option.
- [ ] Look in CopyQ on Linux and Windows for the copied and received items.

**Record:** "Text in every direction" and "Image in every direction". A direction that fails makes the check `fail`. Fill in both tables in `notes.md`.

## 6. Android in the background

- [ ] Leave ClipCascade by going to the home screen. Do not swipe it away.
- [ ] Turn the screen off for at least 5 minutes, then unlock and copy `csb-test background 1` in a browser.
- [ ] Repeat with new text in a messages or notes app, and in one of the phone maker's own apps.

**Record:** "Android background capture" and "Android capture from several apps". Note any flicker or keyboard problem.

## 7. Mobile data

- [ ] Turn Wi-Fi off on the phone and keep Tailscale on.
- [ ] Copy new text and an image in both directions between the phone and one computer.
- [ ] On the computer, run `tailscale status` and note only `direct` or `relay` for the phone.

**Record:** "Works on mobile data". Turn Wi-Fi back on.

## 8. Network destinations

- [ ] **Server:** log DNS lookups while you restart it and copy a few items. Stop with Ctrl+C.

```bash
docker restart clipcascade-test
sudo nsenter -t "$(docker inspect -f '{{.State.Pid}}' clipcascade-test)" -n tcpdump -lni any port 53
```

- [ ] **Linux:** run `sudo ss -tunp | grep python` several times, during startup and while copying. Quick connections can be missed.
- [ ] **Windows:** watch ClipCascade and CopyQ under Network in Resource Monitor, from startup.
- [ ] **Android:** use PCAPdroid for the ClipCascade app. It needs the phone's only VPN slot, so Tailscale must be off and sync will not work. This shows only the app's other destinations.

**Record:** each destination and its purpose in `notes.md`. Write `<server>` for the test server, and names instead of addresses for the rest. Do not save raw output in this repo. The full traffic test comes later.

## 9. Reboot the phone

- [ ] Reboot, unlock, and turn Tailscale on if needed. **Do not open ClipCascade.**
- [ ] Copy `csb-test reboot 1`. Does it arrive? Note it either way.
- [ ] Check the grants, then open the app, tap **Start** and **Allow**, and copy `csb-test reboot 2`.

```bash
adb -d shell dumpsys package com.clipcascade | grep READ_LOGS
adb -d shell appops get com.clipcascade SYSTEM_ALERT_WINDOW
```

**Record:** "Permissions survive a reboot". Use `pass` if both grants are still there and capture works after **Start** and **Allow**, and say in the notes that it needed those taps. If it did not, use `fail`.

## 10. Finish

- [ ] Fill in the date and versions, and delete the "Status" line in `environment.md`. Leave `measurements.csv` with only its header: the gate has no measurements.
- [ ] Correct anything in `CANDIDATES.md` that the test disproved.
- [ ] Read every line for addresses, device names and account names, then run `python3 scripts/check.py --since origin/main` before pushing.

## 11. Undo

If ClipCascade passed and you are going straight on to the benchmark, leave this until after it.

- [ ] **Server:** this deletes only the test server and its data.

```bash
docker rm -f clipcascade-test
docker volume rm clipcascade-test
```

- [ ] **Linux and Windows:** quit both apps, look inside `csb-test` for anything you want to keep, then delete it. On Linux, remove the packages you noted as new.
- [ ] **Android, if ClipCascade was not there before:** `adb -d uninstall com.clipcascade`. This also removes its permissions.
- [ ] **Android, if you already used it:** log in to your own server again. If it did not have the two grants before, remove them:

```bash
adb -d shell pm revoke com.clipcascade android.permission.READ_LOGS
adb -d shell appops set com.clipcascade SYSTEM_ALERT_WINDOW default
```

- [ ] Delete `Download/csb-test` on the phone, and turn USB debugging off if it was off before.
- [ ] Start your usual clipboard managers again, and check them against your list.

[cc-rel]: https://github.com/Sathvik-Rao/ClipCascade/releases/tag/v3.5.1
[cc-admin]: https://github.com/Sathvik-Rao/ClipCascade/blob/6e30f765a6a56306149daf8ff36c05f81cd762dd/README.md?plain=1#L646-L651
[cc-mon]: https://github.com/Sathvik-Rao/ClipCascade/blob/6e30f765a6a56306149daf8ff36c05f81cd762dd/README.md?plain=1#L1345
[cc-size]: https://github.com/Sathvik-Rao/ClipCascade/blob/6e30f765a6a56306149daf8ff36c05f81cd762dd/README.md?plain=1#L150
[cc-linux]: https://github.com/Sathvik-Rao/ClipCascade/blob/6e30f765a6a56306149daf8ff36c05f81cd762dd/README.md?plain=1#L414-L538
[cc-adb]: https://github.com/Sathvik-Rao/ClipCascade/blob/6e30f765a6a56306149daf8ff36c05f81cd762dd/README.md?plain=1#L385-L406
[cc-boot]: https://github.com/Sathvik-Rao/ClipCascade/blob/6e30f765a6a56306149daf8ff36c05f81cd762dd/README.md?plain=1#L1166
[cq-rel]: https://github.com/hluk/CopyQ/releases/tag/v17.0.0
[cq-backup]: https://github.com/hluk/CopyQ/blob/d0c179f75c04974bfe801289ea6e58a1a49535fc/docs/backup.rst?plain=1#L20-L45
