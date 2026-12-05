# BC Tools extensions

Static Blender extension repository for BC Tools. The ZIP packages in this public
repository contain readable add-on source code.

## Publishing BC Tools

Requirements: Python 3.11 or newer, Git, Blender 4.2 or newer, and a clean
checkout of the private `bc_tools` repository at the commit to publish.

Run from this repository:

```powershell
python .\publish.py --blender "C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" --source "C:\path\to\bc_tools"
```

The script packages tracked root Python files and `edge_slice` Python files only,
along with the manifest. Review the selected files before publishing; update the
script if the extension needs other assets. It uses Blender to validate and build
the ZIP and generate `index.json`. An existing version is never overwritten:
increment the manifest version in `bc_tools` before publishing changes. Older
ZIPs remain available but only the latest published BC Tools version is indexed.

Review the ZIP and index, commit both to this repository, and push to `main`.
Configure GitHub Pages to deploy from the root of the `main` branch. Once Pages
is enabled, add the repository in Blender Preferences > Get Extensions >
Repositories using:

`https://bc3po.github.io/bct_extensions/index.json`

For other extensions, adjust the packaging rules and review their contents
before publishing; this script intentionally only supports BC Tools.
