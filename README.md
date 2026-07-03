# IT Relay Node

Desktop application for monitoring Microsoft Outlook inboxes and forwarding selected messages to configured recipients on a schedule.

## Problem

In operational teams, important emails often need to be redistributed to the right people at specific times. Doing this manually is repetitive, easy to forget, and creates a risk of forwarding the same message more than once.

IT Relay Node automates this workflow: it scans Outlook for messages matching sender and subject rules, stores matching emails in a processing buffer, and forwards them to target recipients during configured dispatch windows.

## Features

- Outlook inbox scanning through the Windows COM interface.
- Sender whitelist for limiting which emails are processed.
- Optional subject keyword filter.
- Date range mode: scan from application start or from a selected backdate.
- Scheduled dispatch by weekday and time.
- Duplicate protection using message `EntryID`.
- Custom text block added to forwarded emails.
- Persistent JSON configuration.
- Dark desktop UI built with CustomTkinter.
- Polish and English interface language switch.
- System tray behavior when the window is closed.

## Tech Stack

- Python
- CustomTkinter
- Microsoft Outlook COM automation through `pywin32`
- Pystray
- Pillow
- JSON configuration storage

## Screenshots

Screenshots should be added after running the application on Windows with Microsoft Outlook installed.

Recommended files:

- `docs/screenshots/automation.png`
- `docs/screenshots/schedule.png`

## Requirements

- Windows
- Microsoft Outlook configured with an inbox profile
- Python 3.10+

Install dependencies:

```bash
pip install -r requirements.txt
```

## Running

```bash
python gui.py
```

## Configuration

The application stores user settings in:

```text
config_relay_v3.json
```

This file is generated locally and is intentionally ignored by Git because it may contain email addresses, forwarding targets, keywords, and other private workflow data.

## How It Works

1. The user configures allowed senders, target recipients, an optional subject keyword, scan interval, and dispatch schedule.
2. The scanner reads recent Outlook inbox messages and filters them by sender, subject, and date.
3. Matching emails are added to an in-memory buffer.
4. At configured times, buffered emails are forwarded to the selected recipients.
5. Successfully forwarded messages are removed from the buffer to avoid repeat sends.

## Project Status

Portfolio-ready desktop automation project. The current implementation is optimized for a local Windows workstation with Outlook installed.

Potential next improvements:

- Add structured logging to file.
- Add validation for email addresses and schedule values.
- Add tests for configuration handling and filtering logic.
- Add a packaging workflow for a Windows executable.
