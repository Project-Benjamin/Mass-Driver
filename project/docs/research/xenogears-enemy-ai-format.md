# Xenogears enemy AI scripts

Status, December 7, 2026: **decoded from the retail interpreter.**

- Every dispatch entry (actions 0x01–0x74, conditions 0x80–0x9B) is mapped to its handler in battle overlay 38.
- Each handler was read in MIPS disassembly.
- The decoder `shared/tools/xgbattleai.py` parses all 575 retail AI blocks on the Disc 2 source and re-encodes them byte for byte.
- Its tests are in `shared/tests/test_xgbattleai.py`.
- Some opcodes touch engine tables that aren't named yet. They are marked *partial* in the decoder and in the tables below.
- The first custom script is the Mass Driver Guardian (V180; see [below](#applied-the-mass-driver-guardian)). It was run on the game's own interpreter under emulation, not yet played in an emulator.

Quick use:

```text
.venv/Scripts/python.exe -m shared.tools.xgbattleai --disc <disc.bin> --set 0x41
.venv/Scripts/python.exe -m shared.tools.xgbattleai --file <stats.bin> --definition 0
```

```python
from shared.tools.xgbattleai import parse_stats_file, build_block, encode, encode_imm, validate_block
```

## Where the data lives

| Item | Location |
| --- | --- |
| Enemy sets | 76 sets. Formation byte 0 picks the set (`shared/tools/xgencounter.py`). |
| Stats/AI file | Disc 2 canonical `2618 + 2*set`, Disc 1 `2623 + 2*set`. The model file is the next entry. |
| Interpreter | Battle overlay 38 (canonical 38, LZSS, loaded at `0x8006FAF0`). |
| Loader | A second battle overlay resident at `0x801E4000` in battle; the routine at `0x801E4930`. |

### Stats/AI file layout

| Offset | Content |
| --- | --- |
| 0x00 | 8 × u16: per-definition AI block offset, indexed by the formation's definition number. Slots the set doesn't use point at non-AI data, such as extra 0x170 records; the decoder reports them as "no AI". |
| 0x10–0x2F | zero |
| 0x30 | u16 name-table offset. Name *n* is at `table + u16[table + 6 + 2n]`, in plain dialogue glyphs ending with `00`. |
| 0x32 + 0x170·n | Definition record *n*. The battle engine copies it byte for byte into the battle record (checked against live RAM). |

### Battle records (0x170 bytes, `0x800CCCE8 + slot·0x170`)

- Slots 0–2 are the party and slots 3–10 are enemies; enemy *e* is slot `e + 3`.
- An enemy's record is a byte-for-byte copy of its definition, so the offsets below also locate the fields in the stats file (file offset = 0x32 + 0x170·n + record offset).

| Record offset | Field | Evidence |
| --- | --- | --- |
| +0x04C / +0x04E | on-foot HP current / max (u16) | live party pilots |
| +0x07C | status word; bits 0x8000 / 0x4000 / 0x0002 exclude targeting | target filter `0x8007A628` |
| +0x084 | bit 0x20 excludes a target under filter 0 | same |
| +0x104 / +0x108 | Gear HP current / max (u32) | live Guardian: 31,699 / 36,000 |

Byte stats `00–17` (opcodes 0x28, 0x2A, 0x2B) map to these record offsets:

```text
04 56 E0 E3 58 59 5A 2D 5D 5B 5C 5E 5F 60 61 64 65 66 67 13C B6 140 141 142
```

Word stats `00–17` (opcodes 0x29, 0x2C, 0x2D, 0x5C–0x61) map to:

```text
4E 4C 7C 7E 80 82 84 86 88 8A 8C 8E 110 114 116 120 122 124 126 128 12A 34 36 38
```

So word stat 01 is on-foot HP, 00 is on-foot max HP, and 02 is the status word.

## AI blocks

```text
+0  u16 section 0 offset   turn script      (runner 0x800799C8, from the turn handler 0x80071CA8)
+2  u16 section 1 offset   stored at +4 in the AI state; no runner found
+4  u16 section 2 offset   reaction script  (runner 0x80079AB0; see below)
+6  u16 section 3 offset   batch script     (runner 0x80079C24; see below)
+8  4-byte instructions ... FF FF FF FF
```

- Section offsets are relative to the block; `FFFF` means absent.
- The loader turns them into pointers at `0x800D3400 + enemy·0x40`, at +0, +4, +8 and +0xC.
- Of 575 retail blocks, 91 use more than one section.

What triggers each section:

- **Section 2 (reaction):**
  - Runs for an enemy (slot ≥ 3) from `0x80087E94`, right after `0x80079840` prepares its variables.
  - The preparation sets W[7] to a slot mask passed in by the caller (probably the acting combatant). It copies 5 bytes from `0x800D2CA4` (probably the current action) into B[9]–B[13], and sets B[14] from the mask at `0x800C48E8`.
  - It is gated by a per-enemy flag at `0x800C3D18 + enemy·4`.
  - Opcode `62` inside it makes the runner return 1 to its caller.
  - This looks like a counter-attack hook. The trigger is inferred from code, not seen in-game.
- **Section 3 (batch):** run in a loop for every enemy whose bit is set in the u16 mask at `0x800D2C94`, from the battle-flow routine near `0x80072150`. Which game event sets that mask is not yet confirmed.

### Per-enemy AI state (`0x800D3400 + enemy·0x40`)

| Offset | Content |
| --- | --- |
| +0x00 to +0x0C | section pointers 0 to 3 |
| +0x10 | `L[0..3]`, u32 |
| +0x20 | `W[0..7]`, u16. W values are usually **slot bitmasks** (bit *n* = slot *n*, from the table at `0x800C3448`). |
| +0x30 | `B[0..15]`, u8 |

- The engine writes W[7] and B[9]–B[14] before section 2 runs.
- Other variables persist between turns, which is how scripts keep counters (e.g. "every third turn").

### Execution model (verified in code)

The runner keeps the script pointer in a local, loops until the current opcode is `FD` or `FF`, and clears the command queue first.

1. **Opcode 0x80–0x9B (condition):** evaluated by `0x8007F8C0`, which advances past it.
   - True: execution continues with the next instruction. That may be another condition, so consecutive conditions AND together.
   - False: the skip routine `0x80079948` first passes every opcode ≥ 0x80, which is the rest of the chain and any `FD`/`FF`. It then passes everything outside 0x80–0xEF. Execution resumes at the next condition.
   - `99` switches the evaluator to OR: every condition after it, up to the next action, is ORed into one result.
2. **Opcode 0x01–0x74 (action):** dispatched by `0x8007EF6C` through the table at `0x8006FC3C`, then the pointer advances 4. Opcodes 0x6E, 0x6F and 0x75–0x7F take a fallback that copies the raw instruction into the queue under command `0x80`.
3. **`FD`:** stops the runner. **`FF`:** also stops it, and marks the end of the block.

What that means for authors:

- A script is a sequence of guarded groups: `conditions → actions`, with `FD` to stop.
- A false condition jumps to the **next condition anywhere later in the block**. That can be inside the same FD-terminated run, which gives ladders like `if B[4] >= 1 … if B[4] >= 2 …`.
- If a false condition has no later condition before `FF`, the skip runs past the end of the block into whatever follows in memory. In retail that is the next definition's AI block.
- Retail scripts therefore end with an unconditional `80` group, often repeated as dead padding. About 29% of retail instructions are unreachable.
- `validate_block` follows every condition both ways and warns when a path can escape.
- Exactly one retail block escapes: **Id** (set 0x46, definition 0, section 3). When `B[3] != 1` and `B[2] < 32` it falls into definition 1's turn script and runs that rule.

### The command queue (`0x800D2E5C`, 32 × 8 bytes)

Actions build commands for the battle engine; the queue consumer is not decoded yet. Each entry has 8 fields:

| Field | Meaning | Evidence |
| --- | --- | --- |
| 0 | command type; **writing field 0 commits the entry** | `01 00 v` handler |
| 1 | ability or attack id | `01 01 xx` precedes every attack |
| 2 | second id, perhaps an animation or sequence | `01 02 xx` |
| 3 | usually 0 | |
| 4–5 | parameters for some command types | `3D 04 F2 00`, `01 04 1B 00` |
| 6–7 | target slot mask | `52 06 n` copies W[n] |

Command types seen in retail field 0:

| Type | Seen as |
| --- | --- |
| `01` | the standard attack command |
| `02` | queued just before an attack, with field 4 = 0 |
| `04` | the Cup Knight batch script |
| `0C` | the Cup Knight batch script |
| `0D` | with field 4 = 0xF2 |
| `0E` | the typical "do nothing / end turn" default |
| `0F` | opens every Pedestal turn, with field 6 = 0x1F |
| `20` | written by the engine into queue entry 0 when a script tries to write a party member's stats |

The meanings of types other than `01` are not confirmed. Each `01` also writes byte 3 of the instruction to `0x800C2048`.

The standard attack idiom is the start of the default group in the Pedestal (Guardian) AI, block +0x07C. That group then repeats the pick and the attack, so Pedestal acts twice per turn.

```text
80 00 00 00   if true
4A 01 00 00   W[1] = random Gear-piloting party member
52 06 01 00   queue.cur[6..7] = W[1]           (target)
01 01 33 00   queue.cur[1] = 0x33              (attack id)
01 02 21 00   queue.cur[2] = 0x21
01 03 00 00   queue.cur[3] = 0
01 00 01 00   queue.cur[0] = 1   → COMMIT
```

The whole Pedestal turn script works like this:

1. It rolls `B[0] = random(0..255) % 2` and queues command `0F`.
2. If no Gear target exists (`W[1] == 0`), it attacks on-foot targets twice.
3. Otherwise, on a 0 roll, it uses attack 0x35.
4. Otherwise it falls through to the double 0x33 attack above.

The Guardian boss is this exact script with more HP.

## Opcode reference

Notation: `a b c` are instruction bytes 1–3; `imm` = `b | c<<8`; `slot(W[x])` = the first slot set in mask W[x] (`0x80079E7C`); "filter f" is `0x8007A628(slot, f)`.

A slot passes filter `f` when all of these hold:

- It is present (`0x800D2DCC[slot]`).
- Its targeting byte (`0x800C3EB7 + slot·0x1C`) is 0.
- Its status word has none of bits `0xC002`.
- If f = 0, record +0x84 bit 0x20 is also clear.

"Gear pilot" means party flag `0x800D32A1 + slot·8` is set. It was set for both Gear-piloting members in the captured Gear battle, and the Gear-battle scripts use the Gear pickers.

The "zone" of a slot is byte `0x800C3EB4 + slot·0x1C`.

### Conditions (0x80–0x9B)

| Op | Test | Op | Test |
| --- | --- | --- | --- |
| 80, 9A | always true | 8F | `B[a] != b` |
| 81 | `B[a] == b` | 90 | `W[a] != imm` |
| 82 | `W[a] == imm` | 91 | `B[a] != B[b]` |
| 83 | `B[a] <= b` | 92 | `W[a] != W[b]` |
| 84 | `W[a] <= imm` | 93 | `L[a] == L[b]` |
| 85 | `B[a] >= b` | 94 | `L[a] <= L[b]` |
| 86 | `W[a] >= imm` | 95 | slot `a` status has bit 0x8000 |
| 87 | `B[a] == B[b]` | 96 | `byte[0x800D301C + a·4] == 0` *(partial)* |
| 88 | `W[a] == W[b]` | 97 | `(u16[0x800D39DC] & 3) == 0` *(partial)* |
| 89 | `B[a] <= B[b]` | 98 | every enemy slot has targeting bit 0x80, or `u16[0x800D39DC] >> 5 == 0` *(partial)* |
| 8A | `W[a] <= W[b]` | 99 | OR the following conditions |
| 8B, 8C | `B[a] & b`, `W[a] & imm` | 9B | self targeting byte has bit 0x80 |
| 8D, 8E | `B[a] & B[b]`, `W[a] & W[b]` | | |

### Actions (0x01–0x74)

All arithmetic saturates: byte results cap at 255, halfword results at 0xFFFF, and subtraction stops at 0. Every family of eight runs add, sub, mul, div, mod, and, or, xor in that order.

| Op | Effect |
| --- | --- |
| 01 | `queue.cur[a] = b`; `byte_800C2048 = c`; a = 0 commits |
| 02 | `queue.cur[a] = B[b]` |
| 03 | `queue[b] = queue[a]` |
| 04 / 05 / 06 | `B[a] = b` / `W[a] = imm` / `L[a] = imm << 4` |
| 07 | `G[a] = b` (global u16 table `0x8005A3A0`) |
| 08–0F | `B[a] op= b` |
| 10–17 | `W[a] op= imm` |
| 18–1F | `B[c] = B[a] op B[b]` |
| 20–27 | `W[c] = W[a] op W[b]` |
| 28 / 29 | self byte stat `a` = `b` / self word stat `a` = `imm` |
| 2A / 2C | `B[a]` / `W[a]` = byte / word stat `b` of `slot(W[c])` |
| 2B / 2D | byte / word stat `b` of `slot(W[c])` = `B[a]` / `W[a]`. A party target is refused, and command `20` is queued instead. |
| 2E | `L[a]` = Gear HP of `slot(W[c])` when b = 1; `u32[0x8006EF58]` when b = 2 |
| 2F | **Max** Gear HP (b = 0) or **current** Gear HP (b ≠ 0) of `slot(W[c])` = `L[a]` (record +0x108 / +0x104; checked at `0x8007B834`). A party target is refused. |
| 30 / 31 | `W[a] = G[b]` / `G[b] = W[a]` |
| 32–36 | copies: `B[b]=B[a]`, `W[b]=W[a]`, `L[b]=L[a]`, `W[b]=B[a]`, `L[b]=W[a]` |
| 37 / 38 | clear all B / clear all W |
| 39–3C | write self record +0x14C, +0x156, or bytes +0x150–0x155 *(partial)* |
| 3D | `queue.cur[a] = b`, `queue.cur[a+1] = c` |
| 3E / 3F | `B[a] = random(0..b)` / `W[a] = random(0..imm)`. They use the game's random number generator `0x8003FA38`. |
| 40 / 4A | `W[a]` = random on-foot / Gear party member passing filter b (0 if none) |
| 41 / 49 | as 40 / 4A, but only in the enemy's own zone |
| 43 | as 41, outside own zone |
| 42 / 44 | random on-foot enemy-side slot in / outside own zone |
| 45 / 46 | party member / other enemy with the lowest i16 at `0x800D2E06 + slot·2` *(partial; not HP%)* |
| 47 / 48 | party member / enemy-side slot with the lowest record +0x4C (on-foot HP). 48's self-exclusion is not yet confirmed. |
| 4B, 54, 56, 5A, 5B, 67, 68 | further target-picker variants *(partial)* |
| 4C / 4D | `B[a]` = number of party / enemy-side slots in zone b |
| 4E, 72 | read / write the zone-relation table at `(*0x800D3364) + 0x140` *(partial)* |
| 4F / 50 | count in the zone of a W-selected slot *(partial)* |
| 51 | `B[a]` = `0x800D2CB0[i]` where `0x800D2CE0[i] == b` *(partial)* |
| 52 | `queue.cur[a..a+1] = W[b]` (set the target mask) |
| 53 | `L[a] = u32[0x8006EF58]` *(partial; a counter)* |
| 55 / 69 | read / reset per-enemy byte `0x800D2C8B` *(partial)* |
| 57 | random party member with status 0x8000 (not 0x4000 or 0x0002) |
| 58 / 59 | `B[a]` = party members standing / active enemies |
| 5C / 5D | `W[b]` = random party / enemy slot whose word stat `a` shares a bit with `W[c]` |
| 5E / 5F | the same, Gear pilots only |
| 60 / 61 | 5C / 5E with filter 1 |
| 62 | no-op marker; ends a reaction with a "handled" result |
| 63 | set own targeting byte to `a`. Non-zero makes the enemy untargetable; bit 0x80 also selects a different engine call. |
| 64 | `W[a]` = own slot mask |
| 65 / 66 | `W[a]` = mask of all eligible party / enemy slots; b = 1 Gear only, 2 on foot only |
| 6A–6D | `L[c] = L[a] + L[b]`, `L[c] = L[a] - L[b]`, `L[a] *= b`, `L[a] /= b` |
| 70, 71, 73, 74 | engine writes: a table via `0x800D3278`, the record +0x7A flag bit on every slot, `0x800D2DC0`, and a call to `0x80078508` *(partial)* |

## Building blocks for a boss mechanic

These are already supported by retail opcodes. The Guardian uses HP reads and writes and turn counters; the other items are untested in a modified build.

- **Phases by HP:**
  - `64 06` puts the boss's own slot mask in W[6].
  - `2E a 01 06` reads its Gear HP into L[a]; `2F a 01 06` writes L[a] back as current Gear HP (b = 0 would write **maximum** HP).
  - `06` stores `imm << 4`, so HP constants loaded this way must be multiples of 16.
  - `6C`/`6D` scale it, and `93`/`94` compare it with a threshold in another L.
  - Cup Knight's batch script contains exactly this read, but in an unreachable group, so it has never run in retail.
- **Turn counters:** B[] persists across turns. Use `08 n 01` to count and `85 n k` to fire every k turns.
  - Cup Knight (set 0x0E) uses its B[1] counter for special attack 0x34 every third turn, then resets the counter with `04 01 00`.
  - Id counts in B[2].
- **Invulnerable or hidden phases:** `63 80` makes the boss untargetable; `9B` tests it, and `63 00` reverses it. The visual side and engine call `0x80087EDC`/`0x800883AC` still need an in-game check.
- **Reacting to the player:** section 2 runs when the enemy is the subject of an action, with the acting combatant's mask in W[7] and action bytes in B[9]–B[13]. A "the player must do X" mechanic can test B[9]–B[13] there and set a flag that the turn script reads. Decoding what those five bytes hold is the next research step; capture them in RAM during a known action.
- **Writing:**
  1. Use `build_block` to lay out sections, and `encode`/`encode_imm` for instructions.
  2. Always run `validate_block` to catch escaping skips.
  3. Replace a block only when the stats file has room, or re-lay the whole file.
  4. Update the per-definition offsets at 0x00. Offsets after the AI region (name table at 0x30) must move with it.

## Applied: the Mass Driver Guardian

`modules/mass_driver/tools/xgguardian.py` (`guardian_turn_script()`) installs the first custom script, in the Guardian's isolated set 0x10:

- It keeps the retail Pedestal opening (`0F` command, coin flip, target picks) and attacks.
- **Self-repair:** it reads its own Gear HP into L[0]. L[1] holds the HP recorded at the end of its previous turn, and its first turn compares against maximum HP. If `L[1] - L[0]` is at most the threshold and a repair charge remains (B[2]), it adds the repair amount, caps the result at maximum HP, and writes it back with `2F 00 01 00`.
- **Countdown:** B[1] counts turns. At 4 it queues only the retail idle command (`01 04 00`, `01 00 0E`). At 5 it queues four attacks, each with a freshly picked target, and resets the count.
- **Layout:** the block fills the space of the seven unused AI blocks in the Pedestal file, and all eight definition offsets point at it. The file size and the name table at 0xF9E stay where they were.

To check a script against the real interpreter before building, run `work/enemy-ai-20261207/run_turns.py STATS.bin 1000,1000,5000` (optionally `nogear`). It does this:

1. Loads the V88 battle RAM into Unicorn and writes the stats file over the loaded Guardian file.
2. Clears the variables, as the battle loader does.
3. Calls the turn runner `0x800799C8` once per listed round of party damage.
4. Prints the queued commands, the counters and the Gear HP after each turn.

The harness needs that RAM capture, so it only works with the Guardian's enemy slot and file size.

## Evidence and reproduction

Work files are in `work/enemy-ai-20261207/` (gitignored):

| File | Contents |
| --- | --- |
| `extract.py` | extracts overlay 38 and all 76 sets |
| `extract_exe.py` | extracts `SLUS_006.69` (canonical 22) |
| `state_ram.py` | pulls main RAM from a DuckStation state |
| `run_turns.py` | runs the retail turn runner on a stats file under Unicorn, turn by turn |
| `ai_*.asm` | disassembly listings |

The RAM came from the existing capture `work/runtime_capture/el_regulus_v88_facing_audit/SLUS-00669_1.v88-battle-live.sav`, a Guardian fight. It confirmed four things:

- the enemy file is loaded at `0x800E9710`
- the AI pointer for enemy 0 at `0x800D3400` is `0x800EA2CA` (block + 8)
- the record copy matches
- the HP fields

No public documentation of this format was found. TCRF returned agent-directed text instead of wiki content and was not used.

Open questions, in order of value for a boss mechanic:

1. What triggers section 3, and what the bytes in B[9]–B[13] mean in section 2.
2. The command-type values in queue field 0, other than `01` (attack).
3. The meaning of `0x800D2E06` (used by 0x45/0x46), and the zone table.
4. The remaining partial pickers.
