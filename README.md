# Bedside Ref, personal Reston copy (private)

Keep this repository private. Do not turn on GitHub Pages: a Pages site is public even from a private repository.

- `index.html` is the shipped General Bedside Ref app renamed "Reston Bedside Ref", with one added page, **Reston policies** (menu, under My unit; route `#/policies`).
- `reston_policies.json` holds the 103 Reston policy summaries (read from scanned PolicyStat printouts, December 5, 2026).
- `personal_build.py` makes `index.html`: `python3 personal_build.py <shipped index.html> reston_policies.json index.html`. Rerun it after each new public Bedside Ref build or a summary change.

Open `index.html` from a local copy (for example in OneDrive on the Mac). The current policy and the provider order win on the unit.
