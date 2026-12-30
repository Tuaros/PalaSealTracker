# Changelog

## v1.6.0

- New: Echo dots for the Retribution talent Unsealed Wrath. Up to three dots show your stored Seal copies, drawn as small objects that match the Seal's style (feathers for wings, steel links for chains, a skull with glowing eyes...) or any shape you pick. They only show if you have the talent
- New: the crescents can empty as the Seal runs out, from the top or from both ends
- New: a sound shortly before the Seal ends, with a choice of sounds and of how early it plays
- New: show the crescents always, only in combat, or dimmed out of combat
- Fixed: on clients in other languages the Seal could disappear out of combat and set off a false warning
- Fixed: swap animations were cut short out of combat
- Fixed: unlocking without an active Seal showed nothing to drag; unlocked crescents no longer catch the mouse in combat
- Fixed: a Seal cancelled right after casting it stayed on screen
- Fixed: a silence or stun could make the addon think your Seal was gone. A Seal cleared by mistake now comes back by itself
- The options window is a little wider at its smallest, so nothing is cut off
- New: if Blizzard's Cooldown Manager shows your Seals (Tracked Buffs or Tracked Bars), the addon follows it in combat, so it knows at once when a Seal is cancelled or purged, even during a silence. If you do not have that set up, a tip appears once in chat and in the options
- Removed: the glow when Judgement is ready
- The addon no longer runs on characters that are not Paladins

## v1.5.0

- New: a warning when you are in combat without a Seal. Pick its colour and effect (Blink, Heartbeat, Breathe or Steady), let the screen edges light up too, and add a sound if you like
- New: choose the colour of the faded last Seal
- New: the crescents flare up when Judgement is ready again. Set your Judgement cooldown in the options if it is not 10 seconds
- New styles: Grave Chain, Bone Thorns, Classic, Feathered, Angel Wing, Rune Arc and Holy Cross (19 in total)
- Styles are now picked from a list with pictures instead of clicking through them with arrows
- Both alerts can be tested and turned off in the options

## v1.3.1

- Fixed: a Seal could disappear from the display in combat while it was still active
- The combat check now has to see your current Seal in the current fight before it can clear it

## v1.3.0

First public release.

- Shows your active Seal as two glowing crescents
- 12 styles, custom colours, optional flames and swap animations
- Countdown, resizable options window and minimap button
- Experimental: notices a Seal removed in combat
