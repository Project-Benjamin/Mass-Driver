# Mass Driver in the original campaign

The campaign adapter replaces the Mass Driver recap with the existing playable
chapter at its original place in Disc 2. This is an authored reconstruction;
it does not establish what Square would have built or recover an unfinished
developer dungeon.

## Story boundary

Clean USA Disc 2 field 617, parameter 2, contains Elly's account of traveling
with Emeralda, meeting Citan at Central Control and launching Taura's capsule.
Blocks 14–17 recount the expedition; block 18 describes the nanomachines
spreading. The adapter changes the three-byte call at bytecode PC `0837` into
a jump to the playable surface lift. The existing arrival dialogue explains
the mission and Citan's separate delivery of Vierge and Crescens. No additional
exposition or knowledge of later story events is introduced.

The original director has already selected Elly before this hook. The adapter
loads Emeralda through the native party opcode and temporarily restricts the
party frame to them. Character records, levels, learned abilities, equipment,
money and supplies come from the player's continuing game. They are not copied
from the standalone build's captured save.

The protected Central Control scene, Miang memory, surrounding dialogue,
actors, camera work, timing and sound are byte-identical to the chapter source
before the separately selected speaker-color pass. The native world-map mode
17 launch still plays. Its return to field 617 is diverted once to the existing
Gear recovery scene. That scene returns to 617/2, where the original director
plays block 18, clears its own world-map return bit and continues to field
618/0. Its original roster handling and later story outcomes remain.

The surface departure gives a short Elly response and steps back toward the
lift while the mission is incomplete. It does not open an unrelated world-map
route halfway through the required story event. Save and Continue use the
chapter's ordinary native memory cube and its corrected field-725 save entry.

## Resource and save isolation

The adapter imports 33 room pairs, the isolated Guardian resources, the Repair
Bot's unused shop records and the Video Disk's unused item row. It does not
install the standalone title, New Game route, initial GameState, field/battle
overlays, Story Mode normalization or world-map modifications. The original
two-disc campaign remains the foundation.

The standalone video's original destinations overlap real retail narrative
images. The campaign instead allocates the nine empty FAT records
`2553–2561`, using native field-TIM selectors `88–96`. Retail image resources
`2468–2476` remain untouched. Native CPU execution of the unmodified FE77
preload handler reaches the original file lookup for both the old and relocated
selectors. Actual playback now passes on the explicitly selected historical
campaign-r5 image: all7 stills, all18 caption pages, both arcade textures and
normal camera/control restoration. This result does not certify later media.

Video Disk description 109 is inserted into the already selected item repairs.
Every other indexed description, dimension and unselected packed archive member
is preserved, including the food, ring and other verified tooltip corrections.

| Operand | Campaign use |
| --- | --- |
| `03E8` | Phase: 0 not started; 1 mission; 2 Gear recovery; 3 complete |
| `03EA` | Private mirror of the donor's `014C` room state |
| `03EC` | Private mirror of the donor's `0162` room state |
| `03EE` | Private mirror of the donor's `0164` room state |
| `03F0–03F8` | Existing chapter arcade scores and format |
| `03FA` | Existing chapter treasure and bulkhead flags |
| `03FC` | Existing chapter lift state |
| `03FE` | Existing chapter interlocks, launch and scene flags |

The legacy donor operands are remapped at 98 explicit guarded instruction
sites, preserving the original campaign's `014C`, `0162` and `0164`. The private
state is initialized only when phase is zero; a resumed mission does not reset
its treasures, scores or interlocks. `0000` GameProgress is never assigned by
the adapter. Engine entry bookkeeping, choices, party-position scratch and
native save operand `0054` retain their original purposes.

The local reference audit scanned 730 retail Disc 1 fields and 205 retail Disc
2 fields. It found no decoded variable references to the new state words and
no actual assignments to the existing chapter's high scratch words. This
audit uses the available opcode metadata and is supplemented by exact source
guards and the emitted-boundary state tests; it is not a whole-engine proof.

Retail references to the reused debug rooms remain in scene-preview menus and
test variants. Field 617's preview parameters 6 and 7 are distinct from the
ordinary Mass Driver parameter 2. Several shared scripts also retain dormant
Disc 1 transitions into slots that are already CDMAKE placeholders on retail
Disc 2. The resource audit records these candidates instead of claiming that
no references exist. Guardian enemy set `10` and the newly allocated TIM
selectors have no original Disc 2 field formation/image references.

## Verification status

The focused regressions execute the emitted entry and return branches with
arbitrary live character, Gear and inventory sentinel data, exercise resumed
and completed phases, check the normal Central Control arrival, and verify
native TIM-selector addressability. They also preserve all original field-617
dialogue and all original story bytecode except the single replaced call.

Finite native r2/r3 acceptance now covers ordinary campaign Continue through the
original story hook, the mission with live Elly/Emeralda records, normal random
battles and the 36,000 HP Guardian, native Cube 725 Save/cold Continue, launch film,
Gear recovery and original 617→618 return. The cross-candidate card-only Continue
preserves all 11 character records, inventory and chapter banks. No copied Gear
loadout, granted abilities or battle-stat edits were needed.

Relocated media passed a separate fresh Sony r5 Continue from the genuine
pre-Guardian Cube Save. The real Video Disk was acquired normally; selectors
94,88–93 played all seven images and 18 caption pages. NUKE and Missile Command used
95/96 correctly, accepted normal inputs and restored room camera, walking and
the menu. Arcade victories and high-score persistence are not claimed.

See the [native acceptance record](../../../docs/campaign-native-acceptance.md),
[primary route ledger](../../../work/campaign-20261023/native-mass-driver-acceptance.json),
[card-only Continue proof](../../../work/campaign-20261023/native-mass-driver-save-continue.json)
and [optional-media ledger](../../../work/campaign-20261023/native-r5-md-terminals/native-optional-media-ledger.json).
R5 is historical; pending r6 visual/arrival changes need exact-r6 acceptance.
Full Disc 1/Disc 2 campaign acceptance remains separate from this restored episode.
