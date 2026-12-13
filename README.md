# LibreOffice LibreTranslate

A Calc extension for self-hosted LibreTranslate, with one OXT package for Linux and Windows.

## Installation

Download `LibreOffice-LibreTranslate.oxt` from Releases (or the ZIP artifact from a successful Actions run, then extract the OXT). Open Tools → Extension Manager in LibreOffice, add the OXT for the current user, and restart LibreOffice.

In Calc, open LibreTranslate → Settings, enter the server URL and optional API key, test the connection and save.

## Formulas

```
=LIBRETRANSLATE(A1;"en";"fr")
=LT(A1;"auto";"ru")
```

The optional GOOGLETRANSLATE alias uses the same LibreTranslate server, not Google. It is disabled by default to avoid conflicts with other extensions. Enable it in Settings, save, close all LibreOffice windows (including Quickstarter), and wait for the background deployment before reopening. Disable it in the same way. Do not delete the profile lock file manually.

## Translate selected cells (0.2.0)

Select a contiguous range in Calc and choose LibreTranslate → Translate selection, or use the LibreTranslate command in the cell context menu. Select the source language (including automatic detection), target language and destination.

- **Replace:** translate text in the original cells.
- **Right:** copy the range to adjacent columns and translate the copy. Existing cell data must not be overwritten.
- **New sheet:** copy the range to a new Translation sheet, leaving the original unchanged.

Only nonempty text cells are translated. Numbers and formulas are not translated; copied formulas follow Calc's normal relative-reference rules. Cell formatting and fully selected merged cells are retained in the tested scenarios. Partial merged ranges are rejected. A selection is limited to 10,000 cells.

The progress dialog reports processed cells. Cancel before the write phase to leave the document unchanged; cancellation is checked between requests, so an active HTTP request may delay cancellation. Use Ctrl+Z once to undo a completed range translation, including the copied range or new sheet.

Source and target language preferences are remembered. The interface supports English, Russian, French, German, Italian, Spanish and Luxembourgish. Available translation languages depend on your server.

## Known limitations

- Interactive dialogs, context menu registration and cancellation button behavior require manual GUI verification.
- Mixed character formatting within a single cell is not guaranteed to survive translation.
- Range translation uses individual text requests with caching; large ranges can take time.
- The language list does not guarantee that every source/target pair is supported by the server.

## Upgrading from 0.1.1

Install the new OXT over either previous variant. Server settings are stored outside the extension and retained. The optional alias is disabled after upgrading from 0.1.1; enable it again if needed.

## Verification

CI builds on Ubuntu and tests the same OXT on Linux and Windows. It verifies translation against a mock server, alias activation/deactivation across restarts, and upgrades from the previous release on Linux. Integration tests also cover the three range destinations, grouped undo, formatting and merged-range protection. Interactive dialog behavior still requires manual verification.

## Build

On Ubuntu install libreoffice-calc, libreoffice-dev and python3-uno, then run `bash build.sh`. The output is `dist/LibreOffice-LibreTranslate.oxt`.

## Privacy

Cell text is sent to the configured translation server. The optional API key is stored in a local JSON settings file, not an encrypted credential vault. Use HTTPS for remote servers.
