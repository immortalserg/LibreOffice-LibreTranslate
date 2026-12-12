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

## Upgrading from 0.1.1

Install the new OXT over either previous variant. Server settings are stored outside the extension and retained. The optional alias is disabled after upgrading from 0.1.1; enable it again if needed.

## Verification

CI builds on Ubuntu and tests the same OXT on Linux and Windows. It verifies translation against a mock server, alias activation/deactivation across restarts, and upgrades from the previous release on Linux. Interactive dialog behavior still requires manual verification.

## Build

On Ubuntu install libreoffice-calc, libreoffice-dev and python3-uno, then run `bash build.sh`. The output is `dist/LibreOffice-LibreTranslate.oxt`.

## Privacy

Cell text is sent to the configured translation server. The optional API key is stored in a local JSON settings file, not an encrypted credential vault. Use HTTPS for remote servers.
