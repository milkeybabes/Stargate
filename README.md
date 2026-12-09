# Williams Stargate (1981)

A source-derived native Python reconstruction of the Williams arcade game. The game runs its own fixed-point gameplay, packed-pixel renderer and procedural Williams-style sound synthesis; it does not load arcade ROMs, emulate a CPU or play recorded WAV assets.

![Stargate title screen, rendered by the native game](docs/figures/title.png)

## Quick start

Install Python and the single runtime dependency:

```bat
python -m pip install -r requirements.txt
runme.bat
```

On other platforms, use `python game.py`. Tested development configuration: Python 3.14.3 and pygame-ce 2.5.8 on Windows; the release tests also run without an interactive display. Insert a coin with **5**, then press **1** to start or **2** for alternating two-player play (sufficient credits required). The first launch creates the local cabinet settings file. Native audio is prepared silently before the opening tune; allow the initial diagnostic screens to finish.

## Controls

| Key | Action |
|---|---|
| A / Z | Up / down |
| Tab or Left Alt | Reverse |
| Enter | Fire |
| Right Shift | Thrust |
| Left Shift | Inviso |
| Right Ctrl | Smart bomb |
| Space | Hyperspace |
| 5 / 6 / 7 | Left / centre / right coin slot |
| 1 / 2 | Start one / two players |
| F2 | Operator menu, including sound test |
| F3 | Reset cabinet |
| F5 | Pause / resume |
| F10 | Toggle bezel (stop active AVI first) |
| Shift+F10 | Start/stop numbered AVI recording |
| F11 | Toggle fullscreen |
| F12 | Save numbered native PNG |
| Esc | Exit (back inside operator menu) |

During attract mode, Reverse opens Game Secrets and Hyperspace opens the Hall of Fame. The gameplay bindings can be edited in `controls.json`; use distinct keys and explicit left/right modifier names. The program does not alter Windows accessibility settings.

## Operator adjustments

After startup press F2. A/Z or arrow keys move the cursor; Fire increases/selects, Thrust decreases. Up at the first item or Escape goes back; F2 closes the menu. Select Custom (0) before editing individual difficulty or pricing fields. Factory defaults are 3 ships/3 bombs for one credit, 7 for two credits, extra resources every 10,000 points, difficulty 3, Inviso 10 per ship, four passengers needed to warp, last eligible wave 10. Changes apply to new games. Maintenance resets require a second press to confirm. Sound Test: Up/Down selects hexadecimal command, Enter auditions it, Space stops, F2/Esc returns. Bookkeeping is basic; cabinet text editors and automatic cycling are not implemented.

Settings, credit backup, bookkeeping and persistent records are stored together in `stargate_nvram.json` beside the program. Back up this file before replacing an installation. Factory adjustment restore is separate from score and bookkeeping reset. Daily scores are reset at power-up. Do not commit personal cabinet data.

## Command-line options

| Option | Purpose |
|---|---|
| `--fullscreen`, `--bezel` | Initial presentation |
| `--scale 3` | Window scale |
| `--nosound` | Skip native sound preparation and playback |
| `--sound-test` | Open native command audition screen |
| `--avi FILE` | Record native video from startup |
| `--avi-frames N` | Stop recording after N logic frames |
| `--record-attract` | Normal attract capture (default with AVI unless using a direct test) |
| `--wave N` | Direct wave test (1–255) |
| `--invincible` | Death-disabled testing |
| `--warp-test` | Set up a warp on an eligible ordinary wave |
| `--procatch` | Set up final rescue on wave 1 |
| `--score-test POINTS` | Nonpersistent high-score entry test |
| `--flight-only` | Isolated flight test |

Examples: `runme.bat --wave 6`, `runme.bat --wave 1 --warp-test`, `runme.bat --score-test 120000`, `runme.bat --avi attract.avi --avi-frames 7200`. Direct test options bypass normal coin/start flow and are intended for research, not normal cabinet play. `--score-test` does not persist the injected score.

## Capture and presentation

The native display is 292×240 at 3125/52 logic ticks per second (about 60.096 Hz). F12 writes `screenshots/stargate_0001.png` and subsequent unused numbers. AVI is uncompressed native BGR24 video, with no FFmpeg requirement; the current recording path does not mirror the live sound channel (audio track is silent). Recordings are large. The optional Krakerman artwork is applied after rendering and never changes game logic or the captured image.

## Validation and technical documentation

```bat
python -m unittest discover -v
```

142 automated tests pass on the approved release baseline, covering combat, flight, warp, sound scheduling, scores, palette warnings, cabinet adjustments and difficulty. Player listening and visual checks were performed against MAME during development. This is not a claim of instruction-cycle or frame-exact equivalence.

- [Technical deep dive](docs/TECHNICAL_DEEP_DIVE.md)
- [Illustrated technical white paper (PDF)](docs/STARGATE_TECHNICAL_WHITE_PAPER.pdf)
- [Difficulty parameters, first 30 waves](docs/difficulty_first_30_waves.csv)

## Sources and credits

Original Stargate by Williams Electronics (1981). Research references: [Stargate assembly](https://github.com/historicalsource/stargate), [Defender assembly](https://github.com/historicalsource/defender-1), [Williams sound ROM sources](https://github.com/historicalsource/williams-soundroms) and [MAME](https://www.mamedev.org/). Optional bezel artwork credited to Krakerman. The original game, graphics, artwork and trademarks belong to their respective rights holders. Source-derived tables are retained for educational research. No arcade ROM images or reference recordings are distributed. No blanket license is asserted over third-party material; verify applicable permissions before redistribution.
