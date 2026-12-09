# minecraft-manifests

Scheduled mirror of Mojang's version metadata, pinned through git.

- `data/version_manifest_v2.json` - the launcher manifest
- `data/versions/<id>.json` - the manifest for every version it lists

Files are reformatted (2-space indent, sorted keys) so updates show readable,
minimal diffs.

The workflow runs every 6 hours and commits changes to the default branch.
