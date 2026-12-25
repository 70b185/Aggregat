# New repos to triage (2026-12-25)

Found by `scripts/find_new.py --since 2026-11-25 --code --authors`. Only repos that are in neither `data/projects.yml`, `data/candidates.yml` nor `data/ignore.yml`; an entry disappears once it is added or ignored. Triage: docs/UPDATING.md, "Finding new projects".

9 from the keyword search, 0 new repos of catalogued authors, 0 from the code search.

## Keyword search

| pushed | created | repo | description |
|---|---|---|---|
| 2026-12-25 | 2026-11-03 | [avocadev-labs/USBInstrumentMonitor](https://github.com/avocadev-labs/USBInstrumentMonitor) | Menu-bar apps (Octatrack, Rytm, DLG) that monitor each machine's USB audio on the Mac and send MIDI transport  |
| 2026-12-25 | 2026-12-13 | [avocadev-labs/AvocadoMonitorCore](https://github.com/avocadev-labs/AvocadoMonitorCore) | Shared core for the Rytm, Octatrack and DLG menu-bar apps |
| 2026-12-25 | 2026-11-03 | [avocadev-labs/AvocadoRytm](https://github.com/avocadev-labs/AvocadoRytm) | Analog Rytm MKII panel as a VST3 / Audio Unit / Standalone for Ableton Live 12, built from the USB Instrument  |
| 2026-12-25 | 2026-11-03 | [avocadev-labs/OctatrackBridge](https://github.com/avocadev-labs/OctatrackBridge) | Max for Live devices for the Octatrack MKII: the unit's face in Live, a crossfader and an instrument |
| 2026-12-25 | 2026-11-03 | [avocadev-labs/RytmSwitcher](https://github.com/avocadev-labs/RytmSwitcher) | Max for Live device that switches patterns and kits on the Analog Rytm MKII |
| 2026-12-25 | 2026-11-03 | [avocadev-labs/AvoBop](https://github.com/avocadev-labs/AvoBop) | AVO BOP: Keith McMillen BopPad to Analog Rytm MKII performance controller (Max for Live) |
| 2026-12-25 | 2026-12-05 | [avocadev-labs/ElektronSysExInspector](https://github.com/avocadev-labs/ElektronSysExInspector) | macOS app to inspect, back up, export and restore Analog Rytm MKII SysEx |
| 2026-12-25 | 2026-12-16 | [avocadev-labs/Octamidsyx](https://github.com/avocadev-labs/Octamidsyx) | Sends an Octatrack firmware .syx over MIDI |
| 2026-12-25 | 2026-12-25 | [tnecul/dt2-base-expander](https://github.com/tnecul/dt2-base-expander) | Shared base module for Digitakt II Elekloader modules (BASE-XPAND) |

## Problems

- code search failed: `Octatrack_OS`: HTTP 429: try again in 15.009999165s (https://api.github.com/search/code?page=1&per_page=60&q=Octatrack_OS)
- code search stopped at query 11 of 15 (`Analog-Heat_OS`): GitHub asks to wait 282 s; the queries after it were not run
