# Validation - 2026-11-29

## Source and build checks

- All 28 Python tests pass: binary/source patch integrity, malformed bundles and paths, conservative uninstall, shortcut/registration rollback, and localization completeness.
- All 8 new classes and 51 original-class patches materialize from the pinned original export with exact context and SHA-256 verification.
- FFDec 26.2.1 compiled the 19 changed classes. They were exported back from the final SWF; required imports and the font, heartbeat, and Thai parsing fixes are present.
- The final SWF passes CWS decompression and declared-length checks. The developer binary delta passes a complete reconstruction round trip.
- The embedded catalog matches all 251 entries in `locales/mod-ui.json`, with all seven translations and matching placeholders.

## Runtime interface checks

Private, instrumented copies use separate AIR save namespaces. These hooks are excluded from the distributed game.

- Menu coverage: home, worlds, profiles, multiplayer, connection, and host panels in English, Russian, French, Spanish, Vietnamese, Thai, and Chinese at 1280x720 and 1920x1080 (84 screens). The final French home, worlds, profile, multiplayer, and join screens were visually checked; the original embedded Zantroke family is active for French, Russian, and Spanish, with dedicated embedded families for Vietnamese, Thai, and Chinese.
- Pause coverage: single-player and host controls in the same seven languages and two resolutions (28 screens).
- Checks collect expected captions, font glyph coverage, and text-field bounds, alongside screenshots. An earlier 84-screen AIR run across seven languages and two resolutions reported zero missing labels, glyphs, or clipped text, but its visual review caught that buttons could sit at the panel's bottom edge. The latest join-screen update extends the panel 26 px downward while keeping its header in place, with the buttons centered in the extended lower row. This geometry update was compiled and statically checked; no live visual run was performed.
- The Thai text loader repairs two malformed escapes in the original resource, retaining the translated story.

This checks panel construction and language switching. It is not a complete playthrough, and does not establish that every original quest or gameplay overlay has been visually checked.

## Network checks

- Two real AIR processes connected as host and French-language client in isolated namespaces. Both stayed connected past the previous 30-second idle timeout.
- Operator grant/revoke, unauthorized command denial, host protection, X-Ray permission, and translated command replies were observed.
- Eight bounded loopback probes passed: fragmented handshake, no broadcasts to unauthenticated peers, spoofed host ID cannot grant OP, chat before handshake rejected, oversized header rejected, replayed sequence rejected, premature world-ready rejected, and chat flood rejected.

These tests did not complete a shared world playthrough. The remaining gameplay scenarios are listed below.

## Packaged installer checks

The final standalone EXE is checked in a fresh QA destination: all 50 owned-file checksums, the installed SWF against `payload/manifest.json`, and the bundled `Uninstall.exe` against the setup executable. Clean uninstall removes that installation; a separate preservation run retains an added file and modified documentation. Original saves, the existing game installation, registration, and shortcuts are compared with a fresh pre-test baseline.

The December 2 setup rebuild was installed offline into a new headless QA folder. Its installed SWF passed the CWS/header and expanded-size checks, and the install manifest retained the expected game and icon hashes. The game was not launched; no new in-game visual check was performed for this rebuild.

Graphical wizard layout, shortcut creation, Windows Apps registration, and installed launch were checked during the earlier release preparation. The refreshed package uses the same wizard design. Unattended final-package tests do not claim a new manual GUI walkthrough.

## Gameplay checks still outstanding

- Stop a live world: both peers return to the same room, remain connected, and restart together.
- Inventory import, transfers, drops, combat, creatures, and projectiles throughout a real shared world.
- Fullscreen/minimap portraits mirror correctly without a circle during movement.
- Map hover labels, typing expiry/animation, and moving X-Ray updates during play.
- Full navigation at additional window sizes and aspect ratios.

The bundled AIR 30 runtime remains old. Version 1.0 is still in active development; these checks do not establish public-server readiness or complete regression coverage.
