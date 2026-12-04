# Contributing to IKEA Speaker Sendspin Bridge

The fork focuses on pairing IKEA Bluetooth speakers and keeping them available to a Sendspin server. See the [installation guide](README.md), [translation guide](docs/translations.md), and [speaker delay presets](src/sendspin_bridge/config/speaker-delay-presets.json).

## Develop locally

Use Python 3.13, Node.js 22, and the uv version pinned in [pyproject.toml](pyproject.toml). A playback test needs a Linux host with BlueZ, audio services, and a Bluetooth adapter. Demo mode runs without a speaker.

```sh
uv sync --locked --extra dev
npm --prefix ui ci
```

Run the demo backend and UI in separate terminals. Vite proxies API calls to the local bridge.

```sh
DEMO_MODE=true uv run python -m sendspin_bridge
npm --prefix ui run dev
```

## Test the add-on

```sh
uv run python -m pytest -q
npm --prefix ui test
npm --prefix ui run build
```

For a hardware smoke test, open the add-on through Home Assistant Ingress, scan and pair a speaker, play a Sendspin stream, and check volume, saved settings, and idle connection behavior.

If you change the API, update the OpenAPI document and generated types.

```sh
uv run python scripts/export_openapi.py
npm --prefix ui run gen:api
```

## Package a release

[The add-on directory](speaker-bridge/) contains the Supervisor manifest, Dockerfile, and bundled runtime. Its Dockerfile adds the fork's Python application and UI to a pinned upstream audio image.

1. Update [VERSION](VERSION) and the matching version in [config.yaml](speaker-bridge/config.yaml). Record the changes in [CHANGELOG.md](CHANGELOG.md).
2. Build and verify the archive with Docker and Buildx.

   ```sh
   python3 scripts/build_speaker_addon_bundle.py
   python3 scripts/build_speaker_addon_bundle.py --check
   ```

3. Commit the release inputs and archive together. The [image workflow](.github/workflows/speaker-image.yml) verifies the bundle and publishes the AMD64 and ARM64 image on matching pushes to `codex/speaker-bridge`.
