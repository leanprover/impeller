# Changelog

The changelog documents the changes made in all released impeller versions (i.e.
_application versions_). It roughly follows the [keep a changelog][0] format.
See the [README section on versioning][1] for more information.

[0]: https://keepachangelog.com/en/1.1.0/
[1]: README.md#versioning

## Unreleased

## 0.2.0 (2026-12-17)

| Command           | Output version |
| ----------------- | -------------: |
| `analyze-global`  |          `0.0` |
| `analyze-version` |          `0.0` |
| `build-version`   |          `0.2` |

### Added

- **`build-version`, new cli options `--{update,build,pack,test,lint}-timeout SECONDS`:** \
  Kill the corresponding step if it runs longer than the given number of
  seconds. The build timeout includes `lake exe cache get`.
- **`build-version`, new output field `timed_out` in each build step:** \
  True if the step was killed because it exceeded its timeout.

### Fixed

- Bind `/bin` and `/usr` in the bubblewrap sandbox on NixOS, so `/bin/sh` and
  `/usr/bin/env` are available

## 0.1.0 (2026-12-11)

| Command           | Output version |
| ----------------- | -------------: |
| `analyze-global`  |          `0.0` |
| `analyze-version` |          `0.0` |
| `build-version`   |          `0.1` |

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
- **`build-version`, new cli option `--pack FILE`:** \
  Runs `lake pack` after a successful `lake build` and moves the resulting
  archive to `FILE`.
- **`build-version`, new output field `pack`:** \
  Contains information on the `lake pack` command run when `--pack` is used.
- **`build-version`, new output field `pack_size`:** \
  Contains the size in bytes of the archive created by `lake pack` when `--pack`
  is used.
- **`build-version`, new output field `pack_sha256`:** \
  Contains the SHA-256 hash of the archive created by `lake pack` when `--pack`
  is used.

## 0.0.0 (2026-12-11)

Initial version.

| Command           | Output version |
| ----------------- | -------------: |
| `analyze-global`  |          `0.0` |
| `analyze-version` |          `0.0` |
| `build-version`   |          `0.0` |
