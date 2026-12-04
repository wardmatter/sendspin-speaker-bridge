# Sendspin Bridge

Sendspin Bridge connects classic Bluetooth speakers to a Sendspin server. It is a focused Home Assistant app forked from [Sendspin Bluetooth Bridge v3.2.0-beta.27](https://github.com/trudenboy/sendspin-bt-bridge/tree/v3.2.0-beta.27).

## Install in Home Assistant OS

Add `https://github.com/wardmatter/sendspin-speaker-bridge` as an app repository in Home Assistant, install **Sendspin Bridge**, and start it. Home Assistant builds the app from the runtime included in the repository. The bundle contains the compiled UI and Python code. The build pulls the base image from GHCR if it is missing locally. AMD64 and ARM64 are supported. The app has its own data directory and uses Home Assistant Ingress authentication. Its first speaker port defaults to 9328.

Open the app, choose **Add a speaker**, put the speaker in pairing mode, and select the discovered speaker. After it pairs, save its name. The speaker card reports when the Bluetooth audio output is ready. The Sendspin server is discovered automatically by default and can be set in **Bridge settings**.

Use one bridge per speaker. Stop the previous bridge instance before pairing a speaker already managed by that instance.

## Discovery and connection behavior

- Discovery uses classic Bluetooth and captures name, device class and signal strength before stopping the BlueZ session.
- An A2DP Sink UUID or a Bluetooth playback-device class qualifies a result. Devices without either indication stay out of the speaker list. A playback class is a pre-pairing hint. The card reaches **Ready** only once the Bluetooth link and audio sink are available.
- Qualifying results are ranked by signal strength before limiting the displayed list. Pairing stays scoped to the adapter that found the speaker. BlueZ can use a bounded direct address lookup when a user-selected device is temporarily absent and the adapter supports it.
- Idle playback keeps the connection. Recovery retries grow progressively slower up to five minutes. Automatic recovery does not delete bonds, power-cycle a controller, reload the host audio module, or intentionally disconnect a healthy link. A speaker can still disconnect because of its own power policy, signal conditions or another host.

For Home Assistant installations whose Core password login uses a custom address, the fallback can be set with the add-on option `ha_core_url`. The default is HTTP on the host's port 80. Routine Ingress access uses the already-authenticated Home Assistant session.

## Speaker settings

Open a speaker card's settings to change the speaker name or enter a delay offset in milliseconds. A KULGLASS detected by name starts at 403 ms. An explicit delay remains editable, including 0 ms. On first connect the bridge uses the Bluetooth transport's reported volume, or 10% if the speaker supplies no value. Later connections use the saved volume. Adapter names in Bridge settings apply inside the app.

The artwork for KULGLASS, VAPPEBY and KALLSUP is generated on a transparent background from IKEA's [KULGLASS](https://www.ikea.com/us/en/p/kulglass-bluetooth-speaker-lamp-dark-green-40605267/), [VAPPEBY](https://www.ikea.com/gb/en/p/vappeby-bluetooth-speaker-black-gen-3-90517367/) and [KALLSUP](https://www.ikea.com/us/en/p/kallsup-portable-bluetooth-speaker-yellow-green-50605120/) product references.

## Development

- Run `npm ci` and `npm run build` in `ui`.
- Build the app image from the repository root with `docker build -f Dockerfile.speaker -t speaker-bridge .`.
- Refresh the Home Assistant runtime bundle after changing Python, the UI, or the startup scripts. Stage any new Python files, then run `python3 scripts/build_speaker_addon_bundle.py`. The script builds the web UI in Docker.
- Build the Home Assistant package with `docker build --network=none -t speaker-bridge ./speaker-bridge`. The image publishing workflow checks the bundle against source and builds AMD64 and ARM64 from the same app directory.

Licensed under the MIT License. See [LICENSE](LICENSE).
