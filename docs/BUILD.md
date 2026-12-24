# Building the Windows app

```powershell
.venv\Scripts\pip install -e .[build]
packaging\build.ps1
```

You get `dist\Saygac\Saygac.exe`, which runs from its folder, and `dist\Saygac-Setup-<version>.exe`, the installer.

The script downloads Inno Setup from NuGet and stops if the file is not the expected one. After building, it runs
`Saygac.exe --self-test`, which opens every screen from the finished folder, and stops if something is missing.

The app is a folder and not one big exe, because a one-file exe unpacks itself on every start. It installs for one user, so
no administrator is needed. Uninstalling keeps the log and settings.

## Publishing a version

1. Raise the number in `src/saygac/__init__.py`, add it to `CHANGELOG.md`, and check `prices.json` against its sources.
2. Run `python -m pytest`, then `packaging\build.ps1`.
3. Publish. The tag and the file name must have this form, or Saygac does not offer the version:

```powershell
gh release create v0.2.0 dist\Saygac-Setup-0.2.0.exe --title "Saygac 0.2.0" --notes-file notes.md
```

Drafts and pre-releases are not offered to anyone. Do not replace the file of a published release or delete old ones,
because people go back to them.

Screenshots only ever come from the demo: `python packaging\screenshots.py docs\images`.
