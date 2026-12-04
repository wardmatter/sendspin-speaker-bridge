# Web interface translations

The catalogs live in [`ui/src/i18n/locales/`](../ui/src/i18n/locales/). English is the source and fallback. Home Assistant Ingress uses the language reported by the parent page when a matching catalog is available. Each non-English catalog is loaded on demand.

To add or update a translation, use the same keys as `en.json` and preserve placeholders such as `{name}` and `{count}`. Keep the pipe-separated forms for plural messages. Refer to the [terminology glossary](i18n/glossary.csv) and leave product names and protocol names unchanged.

Run these checks from the repository root.

```sh
npm --prefix ui run check:locales
npm --prefix ui test
npm --prefix ui run build
```

Run `npm --prefix ui run check:locales:strict` when preparing a complete new catalog. Simplified Chinese uses `zh-Hans`. Traditional Chinese requires its own catalog.
