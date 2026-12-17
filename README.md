# Campus Lost & Found

A local Mercy University class project based on [the team's Flask app](https://github.com/natanyanderson/Campus-Lost-and-Found/tree/bb4dbd976410bf88a770fb57b52445cda53f65e4). The original command-line prototype remains in lost_and_found_experiment.py.

## Start on Windows

Extract the whole ZIP first. With Python 3.12 on PATH, double-click Start.cmd. It prepares a local .venv, installs the pinned dependencies if needed, and opens the app in your browser. A fresh installation needs internet access. Keep the terminal open. Press Ctrl+C to stop the server.

## Start manually

Run these commands in the project folder using a Python virtual environment.

    python -m pip install -r requirements.txt
    python app.py

Open http://127.0.0.1:5071 in a browser on the same computer. The Windows launcher selects a free local port automatically and prints the address.

## Demo

1. Search for "307" or "calculator". Open the matching item.
2. Submit a claim with fictional contact details and an identifying feature. A claim stays pending until review.
3. Open Staff review in the footer. Enter the random staff code printed in the terminal. It changes on restart unless the STAFF_CODE environment variable is set.
4. Review the proof and contact the claimant manually if necessary. Approving closes the listing and rejects competing claims. Rejecting leaves the listing open. Sign out when finished.
5. Report a found item and search for it by name, description or location. Check the date sort and refresh to verify persistence. Artwork represents item types.

The original items and claims tables are created automatically in items.db. Three sample records are added only if the items table is empty. Existing data stays in place. CAMPUS_DB can point to a separate SQLite file. Keep databases out of source control.

## Tests

    python -m unittest -v

Tests run with temporary databases. This local demo has no email service, student authentication or campus integration. Use fictional data. A public deployment would need production hosting, staff identity controls and a privacy and retention process for claims.

## Integration

The source ZIP excludes the database and virtual environment. To integrate with the team's Git history, apply the accompanying patch from a clean checkout of bb4dbd9 on a new branch, or copy the source files into that checkout. Do not replace its .git directory.
