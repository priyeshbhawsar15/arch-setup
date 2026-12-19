# Omalauncher widget reproduction kit

19 December 2026 • Arch Linux ARM / Android

Start with [Widget guide](Widget-guide.md) for the page map, dimensions, interactions and acceptance checks. The standalone HTML beside the ZIP contains the same chapters and all illustrations. It can be read offline. Extract this archive to keep relative image links functional in Markdown.

## How to work from this snapshot

1. Match the five-page order and geometry in [layout.toml](settings/layout.toml). Use [style.toml](settings/style.toml) over [defaults.toml](settings/defaults.toml). The separate [Guide preferences](settings/guide-prefs.json) control the four faces. The folder and category samples contain fictitious activity keys.
2. Reproduce the two grid widgets, the common dock and trays, then the four faces. Compare the [illustrations](visuals/) and follow the line references in the guide. PNGs are historical previews, including three early lighting studies. SVGs are illustrative diagrams. Typography, icons and illustrations in a diagram can differ from the native renderer.
3. [Reference listings](reference/) preserve line numbers of the installed 15 visible top-level Owl files. They are text for reading. The first three face listings generalize local names, places and vault identifiers. The third omits the private session and provider readers. Other listings preserve the installed text. [Inventory](inventory.json) records original and reference hashes. Retain source credits and license metadata.
4. Use [synthetic inputs](fixtures.json) instead of live services during development. Treat each field as a source binding, e.g. hr for room status, ot for tasks, wx for weather and gu for Codex limits. Log intended actions during tests. Stub any remaining system and command inputs. Connect personal services separately with the owner's permission. The original generator, helper programs, account files, private pictures and message data are outside this kit.
5. The [Owl manual](owl-docs/README.md) explains the language. Its companion chapters are under [docs](owl-docs/docs/). References in that upstream manual to examples assume the original launcher directory. This archive includes the 34 widget examples as [text listings](examples/), without demo apps or other demo surfaces. None of the samples are active home tiles.

The archive is documentation, with no installer. Some source listings describe actions that control hardware, launch terminals, change packages or send messages. Review and replace bindings before using any code on a live device.
