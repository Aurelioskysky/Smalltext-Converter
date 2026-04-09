# Small Caps Converter

A professional desktop application that converts standard ASCII text to Unicode small caps in YAML and plain-text configurations. Designed for Minecraft server administrators and plugin developers.

## Features

- Converts `a-z` / `A-Z` to Unicode small caps (`ᴀ-ᴢ`)
- Preserves YAML indentation, multiline blocks (`|`, `>`), and inline comments
- Ignores escape sequences (`\n`, `\t`, `\\`), placeholders (`{var}`), and formatting codes (`&x`, `&#RRGGBB`, `<tag>`)
- Live preview, drag-and-drop, dark/light theme
- Thread-safe batch processing with stop capability
- Cross-platform GUI (Windows, Linux, macOS)

## Installation

Requires Python 3.10+ and PyQt6.

```bash
pip install PyQt6
python smallcaps_converter.py