# IKEA Speaker Sendspin Bridge changelog

See the [upstream changelog](https://github.com/trudenboy/sendspin-bt-bridge/blob/v3.2.0-beta.27/CHANGELOG.md) for releases before the fork.

## Unreleased

- Remove retired upstream deployment files, unused frontend components, and their development tooling.

## [0.3.4](https://github.com/wardmatter/sendspin-speaker-bridge/tree/v0.3.4) · 2026-12-04

- Apply recognized model delay presets to existing speakers. Extend the generic speaker background across the card.

## [0.3.3](https://github.com/wardmatter/sendspin-speaker-bridge/tree/v0.3.3) · 2026-12-04

- Clean up the transparent product images.

## [0.3.2](https://github.com/wardmatter/sendspin-speaker-bridge/tree/v0.3.2) · 2026-12-04

- Move model delay presets into a shared file. Add the 200 ms preset for VAPPEBY 20 Gen 3.
- Add Automatic, Light and Dark appearance settings.

## [0.3.1](https://github.com/wardmatter/sendspin-speaker-bridge/tree/v0.3.1) · 2026-12-04

- Replace the KULGLASS product images with transparent cutouts.

## [0.3.0](https://github.com/wardmatter/sendspin-speaker-bridge/tree/v0.3.0) · 2026-12-04

- Add IKEA model artwork and a picker for variants of the same series. Tint cards using the selected product artwork.
- Measure speaker delay with a microphone connected to the bridge host.

## [0.2.1](https://github.com/wardmatter/sendspin-speaker-bridge/tree/v0.2.1) · 2026-12-04

- Keep the compiled UI and Python runtime in the add-on directory so Supervisor can build from its repository checkout.

## [0.2.0](https://github.com/wardmatter/sendspin-speaker-bridge/tree/v0.2.0) · 2026-12-04

- Add control over speaker and adapter names and per-speaker delay. Default KULGLASS to 403 ms.
- Use the speaker's reported volume when available, with 10% as the fallback for a newly added speaker.

## [0.1.0](https://github.com/wardmatter/sendspin-speaker-bridge/tree/v0.1.0) · 2026-12-04

- Introduce the speaker dashboard, Home Assistant Ingress sign-in, guided Bluetooth audio pairing, and a preference for keeping connected speakers available while idle.
