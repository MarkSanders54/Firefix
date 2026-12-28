# Firefix

Browser tweaks: a small set of patches on top of Firefox for Android, built automatically.

- **Back closes the tab.** With no history left, back closes the tab and shows the next one. Firefix only exits after the last tab closes.
- **Back leaves the new-tab screen.** With tabs open, back returns to the tab you were viewing.
- **No download dot.** Finished downloads don't add a dot to the menu.
- **Bookmark files.** The bookmarks menu can import from and export to a standard HTML bookmarks file.
- **Automatic updates.** Firefix checks this repository twice a day, downloads new releases on Wi-Fi and installs them when it isn't in use. **Settings > Update automatically** turns this off. It only works while the repository is public.

GitHub checks daily for a new Firefox release, reapplies `patches/`, and publishes a signed ARM64 APK under Releases. If an update can't be built, it opens an issue. While the repository is private, it opens an issue about the new release instead of building it, unless `BUILD_WHEN_PRIVATE` in `config.env` is `true`.

Signing uses the `SIGNING_KEY` repository secret: a base64-encoded PKCS12 keystore. Never commit the key.

This is an unofficial build. It is not made or endorsed by Mozilla. Firefox source code and these patches are under the [Mozilla Public License 2.0](https://mozilla.org/MPL/2.0/).
