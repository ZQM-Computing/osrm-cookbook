# Installation and runtime prerequisites

## Current offline pattern

The route-summary example reads bundled fixture data and uses the Python standard library. It does not require OSRM, Docker, an OSM extract, credentials, or network access. Requirements: Python 3.11+ and Git.

Linux/macOS:

```bash
python3 -m venv .venv
source .venv/bin/activate
python examples/pattern.py
python -m unittest discover -s tests -v
```

Windows PowerShell:

```powershell
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
python examples/pattern.py
python -m unittest discover -s tests -v
```

## Optional OSRM routing service

Live routing requires an OSRM backend, a compatible OpenStreetMap extract, and preprocessing using the profile/data-preparation workflow for the chosen OSRM release. This repository does not provide a pinned OSRM image, Compose stack, regional extract, or validated preprocessing commands.

Use the official [OSRM project documentation](https://project-osrm.org/) and version-matched deployment instructions. Check extract source, license, region, update date, size, and checksum. Keep the service on loopback or an isolated network; do not expose an unprotected demo service.

**Status: offline fixture is runnable; live OSRM installation and routing API are not implemented or validated.**
