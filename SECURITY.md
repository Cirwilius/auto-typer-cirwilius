# Security Policy

## Supported Versions

| Version | Supported |
|---------|-----------|
| Latest release (1.x) | ✅ |
| Older releases | ❌ (please upgrade) |

## Reporting a Vulnerability

Auto Typer is a free, open-source project maintained on a best-effort basis.

If you find a security issue, please **do not open a public issue** with exploit details. Instead:

- Open a [GitHub Security Advisory](https://github.com/Cirwilius/auto-typer-cirwilius/security/advisories/new) (private report), or
- Open an issue saying only that you have a security concern, and a maintainer will follow up privately.

Please include: affected version, steps to reproduce, impact, and any suggested fix.

We aim to acknowledge reports within 7 days. There is no bug bounty — this is a free project.

## Scope and known considerations

This application is a legitimate automation tool. By design it can:

- Send keystrokes and mouse events to other windows (`keyboard`, `pynput`)
- Read the clipboard (for the Ctrl+V typing method)
- Capture the screen (OCR/screen reader features) — processed locally
- Listen for global hotkeys (F7–F12 by default)

It does **not**:

- Contain telemetry, analytics, ads, or any phone-home functionality
- Store or transmit typed content anywhere (keystrokes go only to the target window)
- Send any data over the network **unless** the user explicitly configures Cloud Sync

### Cloud Sync data transmission

When (and only when) the user enables Cloud Sync, the app uploads a single JSON profile (entries' texts, macros, shortcuts, settings) to the provider the user configures:

- **Dropbox** — via the Dropbox API using the user's own access token
- **Google Drive** — via the Google Drive API using the user's own OAuth refresh token
- **OneDrive** — via Microsoft Graph using the user's own OAuth refresh token
- **Custom HTTP endpoint** — via plain HTTPS POST/GET to a URL the user provides

Credentials are stored in plain text in `autotyper_settings.json` next to the app. Treat that file as sensitive. Sync is **disabled by default**.

### Plugins

Plugins in `plugins/` are arbitrary Python code executed with the user's privileges. Only install plugins from sources you trust.

### Distribution

Releases publish a portable `AutoTyperByCirwilius.exe`. The binary is not currently code-signed, so Windows SmartScreen may warn about an unknown publisher. SHA-256 checksums are published in each release's notes so you can verify your download. You can also build from source — see the README.

### Honest limitations

This project has **not** undergone an independent security audit. The source code is public so you can verify any claim made here. Many antivirus products flag automation tools (`keyboard`, `pynput`) as potential malware because the same techniques are used by malware — this is a false positive, but you should still only download from this repository.
