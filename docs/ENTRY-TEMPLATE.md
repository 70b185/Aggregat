# Template for a project entry

Every project in [`data/projects.yml`](../data/projects.yml) has two layers:

- **The part people read**: `summary`, `story`, `highlights`, `figures`, `good_to_know`. It opens the project's page.
- **The logbook**: `notes`, `version`, `base_os`, `tested_note`, `features`, `contains`. It keeps every detail for
  developers and tools. The page shows it folded under "Details and change log".

Write the first layer like a short, lively blog post for a musician. Everything else goes into the second.

## Copy this

```yaml
- id: my-project
  name: My Project
  summary: "One sentence that says what it is. At most 160 characters."
  story: "Two to four short sentences. What can I play or do now that I could not before? What makes this one different from the others?"
  highlights:                      # optional, 2 to 5 points; without it the page takes short `features`
  - "one thing you can do with it, in a few words"
  - "another one"
  figures: {"Voices": "16"}        # optional, 1 to 3 numbers a musician cares about
  good_to_know: "The one catch to know before trying it."      # optional
  author: handle
  kind: mod                        # mod | loader | emulator | editor | tool | research | resource | request
  devices: [digitakt-2]
  repo: https://github.com/…
  links: {homepage: https://…}     # optional: the current site, web app or patcher
  status: active
  base_os: "1.17"
  version: "v1.2"
  last_activity: 2026-12-22
  tested: not-stated               # unit | partly | emulator | not-stated
  features: ["what it does, point by point, from its README"]
  license: MIT
  notes: "2026-12-22 (README): dated facts, technical detail and news go here."
  sources: ["README (2026-12-22)"]
```

The header of `data/projects.yml` explains every field.

## The fields people read

| Field | Length | What belongs in it |
|---|---|---|
| `summary` | up to 160 characters | What the project is, for somebody who has never heard of it. |
| `story` | 80 to 480 characters, 2 to 4 sentences | What it is like to use and what sets it apart. It carries on from the summary and does not repeat it. |
| `highlights` | up to 5 points of 90 characters | What you can do with it. One idea per point. |
| `figures` | up to 3 | Voices, tracks, models, effects, sounds. Leave it out when no number matters to a player. |
| `good_to_know` | up to 240 characters | A limit, a conflict with another mod, a feature it replaces, or a risk. |

An entry links the current repository (`repo`) and the homepage, if there is one. Leave out old repositories, mirrors,
releases, guides and forum threads; add another link only when it is really needed and fits neither. Version, OS, test state and last
update appear on the page by themselves, so they are never typed into the text.

## How to write

1. **Start with the music.** Say what it lets you play, hear or fix, then how.
2. **Keep it short.** If a sentence can go without the reader missing it, cut it.
3. **Find the one odd or clever thing.** A borrowed chip, an unusual control, the reason the author made it.
4. **Use a number only if a player would.** "16 voices" is fine. Addresses, bytes, commit counts, build numbers, test
   counts and cycle budgets go into `notes`.
5. **Explain a technical word or leave it out.**
6. **No news in the story.** Dates, versions and test results go stale; they have fields of their own.
7. **Claim only what a source says.** No praise of our own ("amazing", "the best") and no guesses. When a project
   says little, write little.
8. **Do not hide a catch.** If it replaces a feature, conflicts with other mods or can cost data, say so in
   `good_to_know`.

## Example

Data dump:

> v0.4.2 (2026-11-30): hook at 0x4012ab30, 3,412 bytes in the cave, 214 host tests green, 12 % CPU at 48 kHz; adds a
> wavefolder in the filter slot, pages 2-3.

The same project for people:

> **story:** "Turn one knob and a plain sine grows teeth. The wavefolder sits where the filter normally does, so every
> track can have its own, and you can lock the amount on each step."
>
> **highlights:** "one wavefolder per track" · "amount can be locked on every step"
>
> **good_to_know:** "A track that uses it gives up its normal filter."

(The project in this example is made up.)

## Before you commit

- [ ] Would a musician who knows nothing about firmware understand it?
- [ ] Does the story add something the summary does not say?
- [ ] Is every claim backed by something in `sources`?
- [ ] Did you look deeper than the README: website, manifests, newest commits ([how](UPDATING.md#look-deeper-than-the-readme))?
- [ ] Are dates, versions, addresses and links out of the text?
- [ ] `python3 scripts/validate.py` passes. It checks that a story is there, the lengths, and that no date, address or link is in it.

## When a project changes

News goes into `notes`. Read `story`, `highlights`, `figures` and `good_to_know` again when the project gains or loses
a main function, when a catch is fixed or a new one turns up, or when the first screen of its README changes.
