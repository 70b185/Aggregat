# The same stock routine on Digitakt II, Digitone II and Syntakt (OS 1.17, 1.12, 1.42; 2026-12-30)

An address table for ports: DT2 1.17, DN2 1.12 and Syntakt 1.42 only (rule C1). The Digitone II column was found by comparing code with the addresses masked, and "new project" is a weak match there. A \* marks a Syntakt routine whose body differs: it was found by its callers and used in an emulator. "Not known" means that the report gives no address. Private builds that use these addresses ran in digikit's emulator on each device, none on a Digitone II or Syntakt unit. Source: {own-findings-1230}.

On 2026-12-30 we looked every address up in the three stock images: the routines start with matching code, and every RAM address is named in its image. What the names say was not checked again for each one. *(not independently checked)*

## Live controllers and MIDI input
- **MIDI handler: CC:** DT2 `0x4011f5c4`, DN2 `0x40120f38`, Syntakt `0x40104258`\*. `[doc]` (static)
- **MIDI handler: channel pressure:** DT2 `0x4011f6e4`, DN2 `0x40121058`, Syntakt `0x401043d4`\*. `[doc]` (static)
- **MIDI handler: pitch bend:** DT2 `0x4011f7fc`, DN2 `0x40121170`, Syntakt `0x401044de`\*. `[doc]` (static)
- **Held notes, a long each, index track x 128 + note:** DT2 `0x44e08b78`, DN2 `0x445e3364`, Syntakt not known. `[doc]` (static)
- **Setter: pressure:** DT2 `0x4002dac0`, DN2 `0x40025bf6`, Syntakt not known. `[doc]` (static)
- **Setter: bend:** DT2 `0x4002dafe`, DN2 `0x40025c34`, Syntakt not known. `[doc]` (static)
- **Setter: mod wheel:** DT2 `0x4002db30`, DN2 `0x40025c66`, Syntakt not known. `[doc]` (static)
- **Setter: breath:** DT2 `0x4002db6e`, DN2 `0x40025ca4`, Syntakt not known. `[doc]` (static)
- **Word a track: pressure:** DT2 `0x8000f060`, DN2 `0x8000dde0`, Syntakt `0x800046f8`. `[doc]` (static)
- **Word a track: breath:** DT2 `0x8000f080`, DN2 `0x8000de00`, Syntakt `0x80004712`. `[doc]` (static)
- **Word a track: mod wheel:** DT2 `0x8000f0a0`, DN2 `0x8000de20`, Syntakt `0x8000472c`. `[doc]` (static)
- **Word a track: bend:** DT2 `0x8000f0c0`, DN2 `0x8000de40`, Syntakt `0x80004746`. `[doc]` (static)
- **Bend as shown on the page:** DT2 `0x4099cb70`, DN2 `0x405cde64`, Syntakt `0x4060d3dc`. `[doc]` (static)
- **Adds depth x source to the destinations of one source:** DT2 `0x400d94b8`, DN2 `0x400db340`, Syntakt `0x40097b24`. `[doc]` (static)

## Tracks, trigs, locks and parameters
- **Parameter to lock number:** DT2 `0x400da03c`, DN2 `0x400dbe28`, Syntakt `0x400a5cc2`. `[doc]` (static)
- **Sets PITCH BEND DEPTH:** DT2 `0x400507f8`, DN2 `0x4004b9ac`, Syntakt `0x40024b08`. `[doc]` (static)
- **Sets LEGATO:** DT2 `0x4005051e`, DN2 `0x4004b6d6`, Syntakt `0x400248ae`. `[doc]` (static)
- **Filter type, read:** DT2 `0x400506ac`, DN2 `0x4004b860`, Syntakt not known. `[doc]` (static)
- **Track level, set:** DT2 `0x4004deac`, DN2 `0x4004966a`, Syntakt `0x40022d8e`\*. `[doc]` (static)
- **Puts a lock trig on a step:** DT2 `0x40059a00`, DN2 `0x400548c8`, Syntakt `0x40029faa`. `[doc]` (static)
- **Takes a trig off:** DT2 `0x40059988`, DN2 `0x40054850`, Syntakt `0x40029f32`. `[doc]` (static)
- **Reads a lock:** DT2 `0x40053c7a`, DN2 `0x4004eaa4`, Syntakt `0x4002740c`. `[doc]` (static)
- **Pointer to the state of recording and held steps:** DT2 `0x44f370c0`, DN2 `0x446488c8`, Syntakt `0x444e23ec`. `[doc]` (static)
- **Marks a held step as used:** DT2 `0x4005ab18`, DN2 `0x40055bc4`, Syntakt `0x400c2de0`. `[doc]` (static)

## Clock and transport
- **Transport, first word:** DT2 `0x43164f94`, DN2 `0x42c5b918`, Syntakt `0x43bd83bc`. `[doc]` (static)
- **Transport, second word:** DT2 `0x43165010`, DN2 `0x42c5b994`, Syntakt `0x43bd8424`. `[doc]` (static)
- **Step a track (copy for the UI):** DT2 `0x44f37ba0`, DN2 `0x446493d0`, Syntakt `0x444e3370`. `[doc]` (static)
- **Next step a track:** DT2 `0x44f37bb0`, DN2 `0x446493e0`, Syntakt `0x444e337d`. `[doc]` (static)
- **Tick in the step a track:** DT2 `0x44f37bc0`, DN2 `0x446493f0`, Syntakt `0x444e338a`\*. `[doc]` (static)
- **Ticks of the step a track:** DT2 `0x44f37c50`, DN2 `0x44649480`, Syntakt `0x444e3400`. `[doc]` (static)
- **Audio clock:** DT2 `0x80004880`, DN2 `0x80005398`, Syntakt `0x800046ec`. `[doc]` (static)

## Project, pattern, clipboard
- **The project object:** DT2 `0x40198b7e`, DN2 `0x4018ac5a`, Syntakt `0x4016e9c8`. `[doc]` (static)
- **The project's settings:** DT2 `0x40041d18`, DN2 `0x4003e40e`, Syntakt `0x40018458`. `[doc]` (static)
- **The project's active kit:** DT2 `0x40041d24`, DN2 `0x4003e41a`, Syntakt `0x40018464`. `[doc]` (static)
- **Pattern save:** DT2 `0x40047ee0`, DN2 `0x400440c6`, Syntakt `0x4001a36a`. `[doc]` (static)
- **Pattern reload:** DT2 `0x400481d6`, DN2 `0x400443bc`, Syntakt `0x40019d78`\*. `[doc]` (static)
- **New project:** DT2 `0x400465e2`, DN2 `0x400428c0`\*, Syntakt `0x4001d16a`. `[doc]` (static)
- **Copy pattern:** DT2 `0x40047934`, DN2 `0x40043b92`, Syntakt `0x4001e2a8`. `[doc]` (static)
- **Paste pattern:** DT2 `0x4004a572`, DN2 `0x400466ee`, Syntakt `0x4001fa0e`. `[doc]` (static)
- **Clear pattern:** DT2 `0x4004a324`, DN2 `0x400464a0`, Syntakt `0x4001f7c0`. `[doc]` (static)
- **Undo of paste and clear:** DT2 `0x400442f0`, DN2 `0x40040702`, Syntakt `0x4001ad70`. `[doc]` (static)
- **Clear track:** DT2 `0x40057ff0`, DN2 `0x40053474`, Syntakt `0x4002bfb6`. `[doc]` (static)
- **Undo of clear track:** DT2 `0x400573a0`, DN2 `0x40052824`, Syntakt `0x4002aede`. `[doc]` (static)

## Pages and drawing
- **Root object of the UI:** DT2 `0x44f37098`, DN2 `0x44648900`, Syntakt `0x444e2334`. `[doc]` (static)
- **Main screen:** DT2 `0x44f370f0`, DN2 `0x44648980`, Syntakt `0x444e23bc`. `[doc]` (static)
- **Class of the SETUP page:** DT2 `0x40208de4`, DN2 `0x401f1b84`, Syntakt `0x401d398c`. `[doc]` (static)
- **Class of the modulation pages:** DT2 `0x4021a4ac`, DN2 `0x40203e80`, Syntakt `0x4023c454`. `[doc]` (static)
- **Data of a modulation page:** DT2 `0x40105a66`, DN2 `0x4010755a`, Syntakt `0x400dfeaa`. `[doc]` (static)
- **SETUP row VELOCITY MOD:** DT2 `0x400c08b2`, DN2 `0x400baee4`, Syntakt `0x4006960e`\*. `[doc]` (static)
- **SETUP row AFTERTOUCH:** DT2 `0x400c0626`, DN2 `0x400bac58`, Syntakt `0x400692fa`\*. `[doc]` (static)
- **SETUP row PITCH BEND:** DT2 `0x400c03c2`, DN2 `0x400ba9f4`, Syntakt `0x40069a7a`\*. `[doc]` (static)
- **SETUP row MODULATION WHEEL:** DT2 `0x400c015e`, DN2 `0x400ba790`, Syntakt `0x40069c5a`\*. `[doc]` (static)
- **SETUP row BREATH CONTROLLER:** DT2 `0x400bfefa`, DN2 `0x400ba52c`, Syntakt `0x40069e3a`\*. `[doc]` (static)
- **Draws the page title (a place inside the routine):** DT2 `0x40069696`, DN2 `0x40063f92`, Syntakt `0x40037e0c`. `[doc]` (static)
- **Draws text:** DT2 `0x40113dc8`, DN2 `0x4011573c`, Syntakt `0x400f8bd0`. `[doc]` (static)
- **Inverts a rectangle:** DT2 `0x401132c0`, DN2 `0x40114c34`, Syntakt `0x400f80c8`. `[doc]` (static)

## The unused "jump at the next step"
- **The unused path for a pattern change at the next step** ([digitakt-2.md](../devices/digitakt-2.md)) starts at DT2 `0x400d7c70` (flag `0x431650e0`), DN2 `0x400d9abc` (`0x42c5ba64`), Syntakt `0x4008ca5a` (`0x43bd84e0`) and Digitakt mk1 1.54 `0x40070492` (`0x4199ecfc`). Each image names its flag exactly twice, in the test and in the clear, so stock never starts it. Tried on the DT2 only, in an emulator. `[doc]` (static)
- **The texts DIRECT START, DIRECT JUMP and TEMP JUMP are in none of the four main-OS images** (Digitakt II 1.17, Digitone II 1.12, Syntakt 1.42, Digitakt mk1 1.54). `[doc]` (static)
