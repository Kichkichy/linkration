# LinkRation

A local-first data-budget and connectivity companion for metered internet, designed with students and mobile hotspot users in mind.

**Status:** v0.1.0 development preview. Working name; PyPI availability has not been confirmed. Not yet published.

## What it does

- Tracks observed traffic on one manually selected network interface.
- Estimates the remaining allowance for a manually entered bundle and expiry.
- Displays 80%, 90%, and exhausted-budget notices.
- Keeps records locally in SQLite and exports CSV.
- Optionally tests TCP reachability and connection time without downloading test files.

GB and MB use decimal units (1 GB = 1,000 MB). No account, telemetry or external service is required for usage monitoring.

## Start on Windows or Linux

Install Python 3.11 or newer. Extract or clone this repository, then run the following from the repository folder:

```sh
python -m venv .venv
```

Windows PowerShell: `.\.venv\Scripts\Activate.ps1` (or use `.venv\Scripts\python.exe` instead of `python` if activation is blocked).

Linux/macOS: `source .venv/bin/activate`

```sh
python -m pip install .
python -m linkration interfaces
```

Choose your interface from the list. Replace YOUR_INTERFACE with its exact name.

```sh
python -m linkration setup --interface "YOUR_INTERFACE" --gb 5 --days 7
python -m linkration status
python -m linkration watch
```

Example: if 1.8 GB was consumed before setup, add `--used-gb 1.8`. The clock starts at setup; enter the remaining bundle duration, rounded as appropriate. Ctrl+C stops the watch. The monitor does not install a background service.

```sh
python -m linkration export usage.csv
python -m linkration export probes.csv --kind probes
```

To start a new bundle, export existing history first, then run setup with `--replace` (deletes the previous bundle's history). Use `--db PATH` before the subcommand to choose a separate database.

### Optional network checks

Use `watch --probe-ip ADDRESS` with a numeric IP address you are authorized to test. You can specify up to two targets, a custom `--port` (443 by default), and an interval of at least 60 seconds. The default interval is 300 seconds. Active probes are disabled by default. TCP checks are not HTTP verification, ICMP ping, speed tests or proof of an ISP outage. Probes use normal OS routing, which can differ from the selected accounting interface.

## Accuracy and privacy

The estimate counts the selected interface's bytes, including LAN traffic; it is not a carrier billing balance. Other devices' traffic is not visible. A counter reset or reboot can make usage incomplete; these gaps are flagged. An undetectable reset or switching Wi-Fi networks on the same interface may affect accuracy. Expiry is an estimate based on the setup time and supplied days. Samples may span time when the monitor was closed and do not identify exactly when bytes were consumed. Keep only one monitoring process per database, and stop it before replacing a bundle. Probe checks may consume a small amount of data; the under-2-MB-per-day overhead goal is not yet benchmarked. Records remain local. No traffic contents are inspected.

## Development

```sh
python -m unittest discover -s tests -v
```

Core calculations, storage and probes are separated for contribution and testing. CI is configured for Windows and Linux, but hosted CI must run after publication.

## Roadmap

- Validate real-world traffic accounting and probe overhead.
- Improve network identity, reconciliation and reporting.
- Add outage episode summaries and opt-in notifications.
- Pilot with students and solicit feedback before a polished release.

See CONTRIBUTING.md for ways to help.
