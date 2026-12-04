# IKEA Speaker Sendspin Bridge

IKEA Speaker Sendspin Bridge connects classic Bluetooth speakers to a Sendspin server. It is a focused Home Assistant app forked from [Sendspin Bluetooth Bridge v3.2.0-beta.27](https://github.com/trudenboy/sendspin-bt-bridge/tree/v3.2.0-beta.27).

## Install in Home Assistant OS

Add `https://github.com/wardmatter/sendspin-speaker-bridge` as an app repository in Home Assistant, install **IKEA Speaker Sendspin Bridge**, and start it. Home Assistant builds the app from the runtime included in the repository. The bundle contains the compiled UI and Python code. The build pulls the base image from GHCR if it is missing locally. AMD64 and ARM64 are supported. The app has its own data directory and uses Home Assistant Ingress authentication. Its first speaker port defaults to 9328.

Open the app, choose **Add a speaker**, put the speaker in pairing mode, and select the discovered speaker. After it pairs, save its name. The speaker card reports when the Bluetooth audio output is ready. The Sendspin server is discovered automatically by default and can be set in **Bridge settings**.

Use one bridge per speaker. Stop the previous bridge instance before pairing a speaker already managed by that instance.

## Discovery and connection behavior

- Discovery uses classic Bluetooth and captures name, device class and signal strength before stopping the BlueZ session.
- An A2DP Sink UUID or a Bluetooth playback-device class qualifies a result. Devices without either indication stay out of the speaker list. A playback class is a pre-pairing hint. The card reaches **Ready** only once the Bluetooth link and audio sink are available.
- Qualifying results are ranked by signal strength before limiting the displayed list. Pairing stays scoped to the adapter that found the speaker. BlueZ can use a bounded direct address lookup when a user-selected device is temporarily absent and the adapter supports it.
- Idle playback keeps the connection. Recovery retries grow progressively slower up to five minutes. Automatic recovery does not delete bonds, power-cycle a controller, reload the host audio module, or intentionally disconnect a healthy link. A speaker can still disconnect because of its own power policy, signal conditions or another host.

For Home Assistant installations whose Core password login uses a custom address, the fallback can be set with the add-on option `ha_core_url`. The default is HTTP on the host's port 80. Routine Ingress access uses the already-authenticated Home Assistant session.

## Speaker settings

Open a speaker card's settings to change the speaker name or enter a delay offset in milliseconds. Known speakers can start with a community-contributed preset. KULGLASS starts at 403 ms and VAPPEBY 20 Gen 3 starts at 200 ms. The bridge can use a generation or size clue when part of the model name is missing. A family name shared by different models keeps the automatic timing behavior until there is enough evidence. A preset can replace an automatic estimate and leaves explicit offsets and calibrations intact. On first connect the bridge uses the Bluetooth transport's reported volume, or 10% if the speaker supplies no value. Later connections use the saved volume. Adapter names in Bridge settings apply inside the app. **Bridge settings → Appearance** offers Automatic, Dark and Light. Automatic follows the browser preference and the selection is saved in that browser.

Artwork is matched for KULGLASS, VAPPEBY, KALLSUP, NATTBAD, BLOMPRAKT, GREJSIMOJS, BADKRUKA and SOLSKYDD. Choose a different color or size from the same series in the speaker's settings. The transparent artwork was generated from IKEA product references. Each variant uses Material Design 3 tonal colors extracted from its image for the card's background and text. See the [IKEA US Bluetooth speaker catalog](https://www.ikea.com/us/en/cat/bluetooth-speakers-46193/) and [VAPPEBY buying guide](https://www.ikea.com/us/en/files/pdf/1b/5c/1b5cedbf/vappeby_oct_2025.pdf).

To measure an offset, open **Speaker settings → Measure with microphone**. Connect a USB or other ALSA microphone to the bridge host and place it near the Bluetooth speaker. Play the test clicks while music is paused. The bridge compares the audio output monitor and the microphone on a common clock. The result estimates the delay from the host audio output to sound in the room, including the connected Bluetooth path. Select **Use as offset** and save to apply the result. The audio samples stay in memory for the duration of the test.

## Contributing delay measurements

Add an entry to [speaker-delay-presets.json](src/sendspin_bridge/config/speaker-delay-presets.json) with the model, Bluetooth family, measured offset in milliseconds and the measurement source. Add a generation and a size in centimeters when other models share the family name. Use aliases for unambiguous hardware identifiers and provide the measurement method or a product reference when available. Only use a family-wide entry when the measurement applies across that family. The optional `artwork_variants` list supplies model IDs when the user explicitly selects an illustration and the advertised name does not identify the model.

## Development

- Run `npm ci` and `npm run build` in `ui`.
- Build the app image from the repository root with `docker build -f Dockerfile.speaker -t speaker-bridge .`.
- Refresh the Home Assistant runtime bundle after changing Python, the UI, or the startup scripts. Stage any new Python files, then run `python3 scripts/build_speaker_addon_bundle.py`. The script builds the web UI in Docker.
- Build the Home Assistant package with `docker build --network=none -t speaker-bridge ./speaker-bridge`. The image publishing workflow checks the bundle against source and builds AMD64 and ARM64 from the same app directory.

Licensed under the MIT License. See [LICENSE](LICENSE).
