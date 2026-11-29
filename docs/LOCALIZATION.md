# In-game languages

The added single-player and multiplayer interface uses the game's seven language choices: English (`en`), Russian (`ru`), French (`fr`), Spanish (`es`), Vietnamese (`vi`), Thai (`ti`), and Chinese (`zh`). Thai retains the original internal `ti` identifier for compatibility.

`locales/mod-ui.json` contains the mod's captions, dialogs, world/profile controls, map labels, typing messages, command feedback, argument hints, and connection notices. The original game keeps its own translated item names, quests, achievements, and other resources. Player names, custom world names, chat messages, command identifiers, and raw operating-system error details are not translated.

Existing labels remember their font role and refresh when the selected language changes. If an embedded font lacks a translated character, labels use the Windows system font. User-created names use a system font directly. Switching language changes the display of default world names without rewriting custom save names.

The original Thai story resource contains two malformed newline escapes. The text loader repairs those exact sequences before parsing; it keeps the Thai translations and does not substitute English text.

Edit the catalog, then update and validate its embedded AS3 copy:

```powershell
python tools\sync_localization.py
python tools\sync_localization.py --check
python -m unittest discover -s tests -v
```

Every catalog entry must have all seven translations with identical numbered placeholders. Source references and the generated catalog are checked before release. Recompile the affected classes and regenerate the source snapshot and binary payload after changing translations; editing JSON alone does not change an installed SWF.

Command names and accepted values such as `/time set day`, `on`, `off`, `true`, and `false` remain stable across languages. Their explanatory argument labels are translated. A joining client advertises one of the seven supported language identifiers so command replies can use that client's language.
