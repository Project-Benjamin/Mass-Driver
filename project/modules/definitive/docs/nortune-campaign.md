# Nortune campaign approach

This authored episode makes a short Nortune street approach and Yggdrasil
boarding playable before the original Yggdrasil IV operation. It is a
source-conscious fan reconstruction, not recovered developer content. Its
current human-scale street replacement still requires exact-media native QA.

Fei arrives in the northern part of the civilian A Block street. An Imperial
City Guard directs him north to an escort. Accepting the escort fades to black
before travel to the Yggdrasil bridge. Sigurd offers the original operation;
waiting leaves control available, and the southern bridge door returns near
the escort without clearing the boarded state. No fetch requirements, rewards
or filler battles precede the shipped Mobile Weapon encounter.

Private114 uses clean USA Disc1 field195, whose native dialogue45/48 identifies
the north gate as the road to the Central District. Bundle996 is151372 bytes,
SHA dd2e009c5b2d415bc4257691ae59f421dc73245052715f791175b16c6fbd851e;
graphics997 is436224 bytes,
SHA4eeabd6d7a22cfc4d43b7c1d4f4445cb4674d4a7aee3483e7d4dbcb50bcc5b36.
The adapter requires the complete clean Disc1 hash
39c547a9afc6da15d847ef81a2c6cea1a6516bdfa562cf13b0999b04e8598bda.
Private115 uses checked native Disc2 bridge290. Resources834–837 are four exact
24-byte unique-sector Disc2 dummy files. No FAT entry is allocated. Every Disc1
map, Disc2 dummy195, and original Disc2 fields198/290 remain unchanged.

Only clone scripts and appended dialogue change. Header model nodes, all actor
banks, graphics, geometry, walkmeshes and encounter components remain exact.
Every old quest, shop, reward, door destination and plot director is retired.
Both guards use195's authentic prebacked bank5, independently identified by
native actor28's direct0B05 initializer and Imperial City Guard dialogue60/61.
Its1892-byte packet has SHA
77ba12d66f7165fc5c2d5f4862351e8e8190de1d15e8c2770526e31d20687f3f.
Big Joe, Rico and other old scene characters remain inactive.

The street keeps its normal native camera at0055..0060: A0 orientation1,
DIP35, focal0x400 (1024), and9D distance0x1600 (5632). Fei retains195's ordinary on-foot init and
time scaleC0. Both new entries explicitly select camera4. Arrival(-25,-1160),
the north escort(-25,-2062), its approach(-25,-1970), bridge return(-25,-1810),
and the guide's approach(-60,-1130) share426 connected material0 triangles.
These are authored entry/staging choices on the original unmodified floor.
The approximately900-unit objective avoids a full-town crossing. Original
doorway entries0/1 have material0x18 and are deliberately replaced rather than
misrepresented as ordinary floor. The escort's B4(1)/WAIT30 black travel fade
uses the native convention. The control-flow test model skips its three-byte
presentation command. On exact r12, ordinary native rotations qualify camera4
at the arrival, midpoint, escort and exact bridge return. Original camera1
hides Fei behind foreground roofs. R13 changes the two entry-camera bytes to4.
Its genuine post-Mass-Driver Save11 run now verifies both automatic114/0 and
114/1 views without any L1/R1 input, ordinary boarding/bridge-door return,
walking and native menu open/close. Full character/Gear/inventory records and
prior chapter banks remain exact. The separate original No06 r13 run also
verifies automatic114/0 before the normal original battle and complete cleanup.

Both original field618 handoffs, PCs0740 and0DC4, preserve surrounding
narration, preparation menus, genuine Save11 and0248 writes. Only four complete
earlier1842 variants are accepted: retail, Nisan, Merkava, or Nisan plus
Merkava, derived through their canonical helpers and checked by size/hash.
Only the two five-byte transitions and an appended gate change. All other
original components and prior chapter appendages remain intact.

The native preparation Save11 is the checkpoint for first and cold-Continue
routes. These short maps have no new Cube; menus disable Save instead of
inventing an unsupported114/115 reload alias. No save format, autosave,
captured state or player-record import is installed. Private03CC bit0 means
arrival, bit1 means boarding, and bit2 means requesting the native operation.
Bit2 is **not victory**: even a committed resume enters original198/8 and
runs its actual event/battle. Both-disc typed/raw/odd03CD/packed scans reserve
the previously unused zero-initialized word. Its44 raw aliases are literal
jump targets or coordinates. No native Disc2/worldmap route enters114/115.

The incoming live roster stays Fei alone. FE42 slot0 uses actual retail handler
8009FCAC, updater8009FD10 and setVar800A3074. Its exact permitted effects are
kernel+22B1=0 and VM words002A=current field,002C=0,002E=0 at800C3A68. These
track current-slot on-foot representation and Gear return position. Both-disc
full9048-byte kernel/2048-byte variable-array CPU comparisons protect all
character/Gear records, equipment, abilities, weight, inventory, availability,
roster and every other variable. This does not claim the VM bank is already
synchronized into saved kernel variables. Original198 retains native
three-slot staging and Bart-only loading.

F7(0,0) explicitly clears the native encounter scheduler instead of relying on
opcode14's inherited name. Handler8008E85C clears timer800B2298,
count800B229C and countdown800B2294. With other gates enabled, scheduler80079288
exits at800792F4 before selection/RNG;64 repeated CPU calls per disc have no
non-stack writes. Exact source encounter components are retained. Ordinary
movement on the new street passes in r12 and r13. These bounded runs contain
no street encounters; they do not exhaust every possible play duration.
The original operation cue3A at198:007D continues across the
approach and escort as an authored continuity choice; no new music is added.

Confirming the operation enters unchanged198/8: ancient records/Roni Fatima,
transformation, cameras, sound, BartGear18, ability0400, FE84 config8, and
return618/0 stay native. Original618 sets GP0102 and first assigns BartGear10
at0679. Its later actor30/script5 assigns BartGear12 at22C6 before06D9. Both
writes are preserved without duplicate restoration. Dialogue adds no early
mutation knowledge or Rico/Kaiser inheritance revelation.

Native r10 independently passed genuine coldSave11, menus, ordinary walking,
choices, bridge return, original transformation/normal victory, GP0102,
final0/9/1 roster, BartGear12/SwordCitanGear11, and downstream Soylent arrival.
Its source198 overview made the cast unreadable. Native r11's closer1000
framing made the cast readable but exposed the cinematic miniature's wrong
human/world scale. R12's human-scale195 replacement passes the full genuine
post-MD route and an original No06 compatibility route through normal victory,
response maps and Soylent. Its first-story route separately plays from the
genuine725 Cube through normal Guardian victory, protected memory/film and
native recovery; the live caller return0736 proves the distinct0740 hook.
R12's failed automatic framing remains recorded. R13's exact prepared-resource
comparison changes only the two street and one inn camera bytes; its own
bounded runs verify automatic arrival/return and inn behavior. A deliberate
battle-failure matrix and complete final-candidate playthrough remain separate.

Evidence: `work/campaign-20261023/native-r13-street-verification.json`,
`native-r13-mutation-compat/mutation-native-verification.json` and the frozen
`campaign-r13-freeze-completion.json`. No activation or whole-game completion
is established by these bounded checks.
