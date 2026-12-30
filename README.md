# PalaSealTracker

A light World of Warcraft addon for Paladins on WoW Forever (interface 16001). It shows your active Seal as two glowing crescents, one on each side of your character.

![All styles](docs/all_styles_preview.png)

## Features

- 19 crescent styles, chosen separately for each Seal, with optional flames
- Custom colour for each Seal, with a button to restore the default
- Countdown, and a pulse shortly before the Seal ends
- Swap animations: crossfade, zoom, flip, sweep in and flash
- Warning when you are in combat without a Seal: your own colour, four effects, glowing screen edges and an optional sound
- Echo dots for the Retribution talent Unsealed Wrath, shaped to match each Seal's style
- Crescents that empty as the Seal runs out (optional)
- Sound before the Seal ends (optional)
- Show always, only in combat, or dimmed out of combat
- Resizable options window and a minimap button
- Light: nothing runs in the background when there is nothing to show

![Echo dots](docs/echo_dots.png)

## Install

Copy the addon into `Interface\AddOns\PalaSealTracker`, so that `PalaSealTracker.toc` is directly inside that folder.

## Noticing a lost Seal in combat

Addons cannot read your buffs in combat. For the best result, go to Esc > Options > Gameplay Enhancements > Cooldown Manager, enable it, open Advanced Cooldown Settings and put **Seals** under Tracked Bars or Tracked Buffs: the addon then follows it, even while you are silenced. Without it, the addon watches whether Judgement can be used.

## Commands

| Command | What it does |
|---|---|
| `/pst` | Open or close the options |
| `/pst lock`, `/pst unlock` | Lock the crescents, or unlock them to drag |
| `/pst reset` | Reset the position |
| `/pst status` | Show the current Seal and the state of the combat check |
| `/pst echo` | Show the Echo count and whether the talent was found |
| `/pst minimap` | Show or hide the minimap button |
| `/pst help` | List the commands |

## Development

`tools/` holds the scripts that make the artwork and the tests. It is not part of the released addon.

    pip install lupa
    python3 tools/run_test.py . tools/harness.lua

## License

MIT, see [LICENSE](LICENSE).
