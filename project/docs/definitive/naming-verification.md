# Naming correction

The retail naming screen treats encoded lowercase `s` (`4F`) as trailing
padding. Committing `Boss` therefore writes `Bo`; `Kislevs` becomes `Kislev`.
The native space is `10`. The Bug fixes option corrects that delimiter on
both USA discs.

Canonical resource2600 changes only offset `0x6BD8`: `4F`→`10`, in the
`ori t1,zero,immediate` at `0x801CBBD8`. Its 28,980-byte retail identity is
`6ce24a96a62ac897e83dff7d0bb4bb22bcafdef11b6d577ef8e1e30533bbba4b`;
the corrected identity is
`12164bf4c2273a9963960c19f2b749abdb7c4333f411c5cd12533ffb8de646e3`.
Unknown inputs and repeated application are refused.

[Native instruction tests](../../modules/definitive/tests/test_naming_fix.py)
execute the original and corrected commit loop on both discs: 1,768 cases,
all31 name slots, three alias arrangements, every encoded final glyph,
trailing spaces/`s` and the18-byte input boundary. Each compares the entire
9,048-byte saved kernel against its expected result. The original18-byte
writer limit,20-byte records, alias writes and all-padding behavior are
preserved. Composition tests retain the correction alongside the existing
battle, menu, item, XP and encounter repairs.

The minimal output also matches the user's local Perfect Works0.11.4
bug-fix-only2600 on both discs. No other changes from that package are
imported. [Source investigation](../../work/campaign-20261023/naming-source-audit/assessment.json)
and [original/candidate CPU proof](../../work/campaign-20261023/naming-source-audit/native-naming-commit-proof.json)
retain the qualification evidence.

Exact historical r13 Disc2 also passes the native UI and persistence check.
Ordinary Yggdrasil travel reaches293's naming NPC. Native Gear15 selects
name26; entering `Boss` retains both final lowercase letters. Reopening
the screen displays `Boss`. A genuine bridge290 Cube Save and fresh Sony
card-only Continue retain it, and Gear status renders the saved name.
The two clean runs total47,545 frames.

[Acceptance receipt](../../work/campaign-20261023/native-naming-save-cold-acceptance.json)
binds the media, inputs, captures and unchanged original cards. All11 character
records,20 Gear records, inventory and28 private chapter words match across
Save/cold Continue; all31 name strings agree. Nontext bytes after their NUL
terminators can rebuild and are recorded rather than claimed byte-exact.
The commit boundary separately preserves all30 other complete name records.
Disc1's naming UI is not traversed here; its identical patch retains separate
CPU qualification. This is bounded acceptance, not a whole-game test.
