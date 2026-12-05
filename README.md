# SMB3 World 1-1 — partial Famicom Disk System port

`smb3_1-1.fds` is a single-sided FDS disk image (65,516 bytes incl. 16-byte header) that boots straight into
World 1-1 (no title screen). It was generated from the public disassembly
<https://github.com/captainsouthbird/smb3>; no ROM is needed (the repo ships its graphics as PCX).

## What is ported
| Area | How |
|---|---|
| Mario walk/run acceleration, friction, skid (`Player_GroundHControl` + tables) | **Extracted verbatim** from `prg008.asm`, NESASM -> ca65 syntax only |
| Jump, variable jump height, gravity (`Player_JumpFlyFlutter`, `Player_SpeedJumpInc`) | verbatim |
| Velocity integration (`Player_ApplyX/YVelocity`, 4.4 fixed point) | verbatim |
| Object physics (`Object_Move`, `Object_ApplyX/YVel`, `Object_AddVelFrac`, `Object_HitGround`, `Object_FlipFace`, gravity/max-fall tables) | verbatim from `prg000.asm` |
| Goomba behaviour (normal-state path of `ObjNorm_GroundTroop`, walk speed table, animation timing) | transcribed, calls the verbatim routines |
| Level 1-1 tile map | produced by running the **original** `LevelLoad_TS1` + generators in a 6502 interpreter, then cropped to the 15 visible rows |
| Tiles | original 16x16 -> 8x8 layout tables (`Tile_Layout_TS1`), original palette (`Setup_PalData`), original solidity rule (`tile >= Tile_AttrTable[tile>>6]`) |
| Graphics | original BG CHR pages $08/$09/$60/$61; small-Mario frames ($3E $3F $40 $41 $4E $4B) and Goomba frames repacked from the original pages into one 4 KB sprite bank |

## What is NOT ported (replaced or missing)
* `Player_DetectSolids` (original tile collision) is replaced by a small, new collision routine: full-solid tiles only,
  no slopes, no block bumping (`?` blocks/bricks are just solid), no one-way platforms.
* Suits/power-ups, P-meter and flight (`Player_Power` stays 0, so top speed is the run speed $28), swimming, Kuribo's shoe.
* Enemies other than Goombas (Koopas, paratroopas, piranha plants, ...), fireballs, coins/items, scoring, timer.
* Status bar (it needs the MMC3 scanline IRQ, which the FDS lacks), title/map screens, music/sound.
* Screen above row 12 (only reachable with flight), scrolling back to the left, the end-card roulette and level clear
  (reaching the end just restarts the demo). Death is simplified (hop, fall, restart).
* Player/Goomba interaction (stomp = bounce + squash, side touch = death) is simplified, not the original `Player_HitEnemy`.

## Verification (all run headlessly; see `tools/`)
* `difftest.py`: original ROM routines vs. the extracted ones on 60,000 random states: **0 mismatches**
  (also fails when one table byte is deliberately corrupted, so it is not vacuous).
* `difftest_obj.py`: original `Object_Move` vs. port on 30,000 random objects: **0 mismatches**.
* `test_game.py`: walk top speed = $18, run top speed = $28, tap vs. hold jump heights, nametable/attribute
  contents identical to the level map, worst-case main-thread work ~3.4k of ~29.8k cycles per frame.
* `test_tour.py`: scrolls the whole level; streamed nametable columns match the map at every frame; end-of-level restart works.
* `test_goomba*.py`: Goombas walk at the original 0.5 px/frame, animate, snap to floor, turn at walls, can be stomped.

### Not verified (important)
* **I could not run this on a real Famicom Disk System or in a real FDS emulator.** The "emulator" is a small harness
  (`tools/emu.py`: py65 + a minimal PPU model) that parses the .fds exactly as the BIOS loader would, but it does not
  model BIOS behaviour. Points where real hardware/emulators could differ:
  - BIOS NMI dispatch: I set `$0100` to `$C0` and point *all three* NMI vectors ($DFF6/$DFF8/$DFFA) at the same handler.
  - Mirroring is set by clearing bit 3 of the BIOS's `$4025` shadow at `$FA`.
  - The packer writes the required first `KYODAKU-` file: 224 bytes of BIOS-matched approval nametable
    data at PPU `$2800`, file type 2. It is included in the boot-read range.
  - The `.fds` image format omits physical disk gaps and CRC bytes; emulators reconstruct these.
* If it does not boot in your emulator, the first suspects are the disk header fields (`tools/mkfds.py`) and NMI/`$0100`.

## Build
Needs cc65 (`ca65`/`ld65`), Python 3 with Pillow and py65, and NESASM only for the one-time asset pipeline.
Paths in the scripts are hard-coded to the sandbox layout (`/home/claude/...`); edit them for your machine.
1. `pipeline/`: assemble the disassembly with NESASM, run `extract11.py` and `attr.py` (produces `level11.json`, `attr11.json`).
2. `./build.sh` -> extracts physics, builds assets, assembles, links, packs `build/smb3_1-1.fds`.
3. `python3 tools/test_fds_layout.py build/smb3_1-1.fds` -> checks the BIOS approval file and boot-file ordering.

## Legal note
The image contains Super Mario Bros. 3 code-derived logic, level data and graphics (c) Nintendo. It is meant for
personal research/preservation use alongside the public disassembly; do not redistribute the generated disk.
