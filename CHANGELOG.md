# Changelog

The changelog documents the changes made in all released impeller versions (i.e.
_application versions_). It roughly follows the [keep a changelog][0] format.
See the [README section on versioning][1] for more information.

[0]: https://keepachangelog.com/en/1.1.0/
[1]: README.md#versioning

## Unreleased

### Added

- **`build-version`, new cli flag `--update`:** \
  Runs `lake update` before running `lake build`, `lake test`, and `lake lint`.
- **`build-version`, new output field `update`:** \
  Contains information on the `lake update` command run when `--update` is used.
- **`build-version`, new output field `updated_toolchain`:** \
  Contains the toolchain (pre-override) after the `lake update` command when
  `--update` is used.
- **`build-version`, new output field `updated_manifest`:** \
  Contains the lake manifest file after the `lake update` command when
  `--update` is used.

## 0.0.0 (2026-12-11)

Initial version.

| Command           | Output version |
| ----------------- | -------------: |
| `analyze-global`  |          `0.0` |
| `analyze-version` |          `0.0` |
| `build-version`   |          `0.0` |
