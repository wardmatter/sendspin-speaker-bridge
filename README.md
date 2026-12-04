# IKEA Speaker Sendspin Bridge

[简体中文](README.zh-CN.md)

A Home Assistant add-on built primarily for **IKEA Bluetooth speakers**. It lets a Sendspin server play audio through them over classic Bluetooth. Other A2DP Bluetooth speakers can also connect and use a generic speaker card.

![Demo of the speaker dashboard with KULGLASS, VAPPEBY 20 Gen 3, and NATTBAD cards](docs/images/speaker-bridge-demo.webp)

## Install and pair

Requires Home Assistant OS on AMD64 or ARM64, a Bluetooth adapter available to Home Assistant, and a Sendspin server.

1. Add `https://github.com/wardmatter/sendspin-speaker-bridge` as a repository in the Home Assistant add-on store.
2. Install and start **IKEA Speaker Sendspin Bridge**, then open its web UI.
3. Choose **Add a speaker**, put the speaker in pairing mode, then select it and save its name. The card shows **Ready** when the Bluetooth audio output is available.

The bridge discovers the Sendspin server by default. Set the server manually in **Bridge settings** if needed. Use one bridge per speaker. The add-on keeps the Bluetooth link open while the speaker is idle when possible.

## Speaker settings

- **Artwork and names.** Rename a speaker or choose artwork for another color or size in the same IKEA series. Artwork covers KULGLASS, VAPPEBY, KALLSUP, NATTBAD, BLOMPRAKT, GREJSIMOJS, BADKRUKA and SOLSKYDD.
- **Delay.** KULGLASS uses a 403 ms preset, and VAPPEBY 20 Gen 3 uses 200 ms. If Bluetooth reports only “VAPPEBY,” select the matching Gen 3 variant in the speaker settings. You can enter an offset or measure it with a microphone connected to the bridge host. Manual and measured offsets take priority.
- **Appearance.** Select Automatic, Light or Dark in **Bridge settings**. Automatic follows your browser.

## Contribute

Share a measured offset in [speaker-delay-presets.json](src/sendspin_bridge/config/speaker-delay-presets.json). Include the model name, offset in milliseconds, and how it was measured. Add the generation or size if the series has multiple models.

Forked from [Sendspin Bluetooth Bridge](https://github.com/trudenboy/sendspin-bt-bridge/tree/v3.2.0-beta.27). Artwork is based on [IKEA product references](https://www.ikea.com/us/en/cat/bluetooth-speakers-46193/). Licensed under the [MIT License](LICENSE).
