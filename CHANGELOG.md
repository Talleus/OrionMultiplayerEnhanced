# Changelog

## 1.0 — 2026-11-29

- Harden TCP framing, packet schemas, sequence checks, handshake state, connection limits, and rate limits.
- Replace AMF profile/inventory transport with bounded JSON and validate profile, stack, and replica state.
- Restrict network-driven creature/projectile creation to known game classes; bound snapshots and buff lists.
- Isolate guest inventory and profile saves; require the host to explicitly import a guest character.
- Prevent inventory count overflow, validate chest transfers, and drop the exact matching item stack.
- Bound chat history and restore shortcut/registry state if installation fails; restrict uninstall cleanup to known shortcuts.
- Keep the public release name and compatibility label at 1.0; wire protocol is version 5.
- Render profile-slot names with a system font so lowercase and Cyrillic names remain readable.
- Refresh existing lobby fonts when switching languages so menu captions and button labels remain visible.
- Translate the added single-player, multiplayer, profile, pause, map, typing, command, and connection interface into all seven supported game languages.
- Refresh embedded Zantroke fonts for all seven languages, with glyph-aware system fallback and readable arbitrary character/world names.
- Center the Connect and Back controls together on a solid lower shelf in the join-lobby panel; recheck French text and button geometry at full HD.
- Repair two malformed newline escapes in the original Thai story so selecting Thai does not fail JSON parsing.
- Send connection heartbeats while waiting in a lobby so idle clients stay connected.
- Open the removal confirmation when the installed Uninstall.exe is launched directly.
- Allow setup to update a registered OrionMultiplayerEnhanced folder in place: stage the new build, replace and remove only owned files, preserve user files, and restore the previous install if the update fails.
- Remove the join-lobby close icon, raise Connect/Back, and extend the lower shelf beneath both buttons.
- Use the original character portrait with a transparent background for setup and installed shortcuts.
- Limit main-menu label hiding to actual text fields, and remove unused button handlers and the extra colored text shadow.

## 1.0 — 2026-11-27

- Package the complete working modified edition in an offline Windows installer; only the destination folder is requested.
- Use a conventional Windows wizard with Russian/English text and the original Orion character face.
- Create desktop/Start menu shortcuts, Windows Apps registration, and an installed `Uninstall.exe`.
- Verify the bundled archive, installed files, and SWF; preserve external saves and added/modified files during removal.
- Fix lobby construction imports and client/server packet dispatch.
- Add chat typing, return-to-lobby flow, map improvements, and X-Ray controls.
- Add host-assigned operators and server-authorized commands.
- Replace network Back navigation with green panel buttons.
- Rename join panel and place Back beside Connect; lower both buttons by 10 UI units.
- Publish all 8 new classes, integration patches for all 51 changed original classes, build tools, and English/Russian documentation.
- Keep original game components outside the source-code MIT license. See THIRD_PARTY_NOTICES.md.
