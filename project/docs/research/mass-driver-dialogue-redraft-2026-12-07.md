# Mass Driver dialogue redraft — December 7, 2026

**Status: approved and installed.** V177
(`mass-driver-v177-dialogue-20261207`) installed the redraft. V178
(`mass-driver-v178-lore-pass-20261207`) adds the approved lore pass: Elly's
opening and closing narration (her name tag, no quotation marks), Emeralda's
candle memory on the train, the M.H. initials, the rockets line in magazine
5, and the capsule program check with Citan's pause. This is the exact
installed V178 text of every changed block: all 51 were decoded from the
staged build and match word for word. The stairwell scan text (fields 375 and
723) is recorded in `work/mass-driver-dialogue-20261207/stair_scan_text.py`.
Unchanged blocks read as in the V173 transcript.
Source of truth: `work/mass-driver-dialogue-20261207/proposal.py`.
In-game acceptance (pagination, pacing, a full playthrough) is still pending.

## Direction

- Shorter, more human, in the characters' own voices.
- Emeralda knows nothing about the Mass Driver, but Zeboim machines feel like
  home: the hum, the robots, the little machines in the capsule. Her canon
  memories (a clear tube, Kim, then "everyone was gone" and a long dark) meet
  the records of how Zeboim ended.
- The records tell one human story: Aron (systems), Lena (guidance), their
  daughter Mira, and Mara (payload safety). A civilian launcher meant to send a
  satellite up was converted to launch nuclear warheads. Orders arrive through "the
  Adviser's Office" and nobody ever signs them, which sets up the protected
  Miang memory without naming her.
- The lore arc is explicit: Zeboim built the Mass Driver to launch satellites,
  converted it to launch nuclear weapons, and now it launches the Limiter release.

## Unchanged

The protected Miang memory (Central Control blocks 21–34 and 36), all menus
and their choices, item messages, airlock timing text, corridor and door signs,
the news broadcast, and dormant blocks the game never shows. Clue values
(0320, A-2 B-5 C-8 D-4) and where they appear stay the same.

**Totals:** 51 blocks rewritten; 231 pages → 170 pages.

### Opening at the surface lift
`field_361_zeboim_access_tunnel.authored.json` block 0 · 7 → 10 pages

```text
NARRATION:ELLY: "Beneath the ruins of Zeboim lay the Mass Driver."

NARRATION:ELLY: "It was a graveyard for a race of people who destroyed each other over pride and arrogance."

ELLY: "So this is the Mass Driver. The power's still on..."

EMERALDA: "Humming lights... Emeralda know this sound."

ELLY: "Zeboim built it to launch satellites. In the end, it launched their nuclear missiles."

EMERALDA: "And now?"

ELLY: "Now it sends up Taura's capsule. The nanomachines should release the Limiter."

ELLY: "Citan's bringing our Gears in through the hangar. We'll meet him at Central Control."

EMERALDA: "Emeralda go first! You just watch."

ELLY: "All right. But we stay together, okay?"
```

### Elly, lift remark
`field_361_zeboim_access_tunnel.authored.json` block 1 · 1 → 1 pages

```text
ELLY: "The controls must be below. Let's find a directory."
```

### Emeralda, lift remark
`field_361_zeboim_access_tunnel.authored.json` block 2 · 1 → 1 pages

```text
EMERALDA: "Still running, after so long... Good lift!"
```

### Computer inside the stopped train
`field_397_subway_end.authored.json` block 0 · 4 → 8 pages

```text
  PERSONNEL TRAIN
  SERVICE SUSPENDED
  No departures scheduled.

  SAVED SHIFT TIMETABLE
  Arrival / Departure
  06:00 / 06:15
  14:00 / 14:15
  22:00 / 22:15

  CREW MESSAGES
  To whoever takes the 06:15
  window seat every morning:
  the night shift would like
  a turn. - Bank Two crew

  Cake in the break room after
  the 22:00 shift. Tomas turns
  fifty. Someone bring
  candles!

EMERALDA: "Candles... Kim put many candles on cake for Emeralda, long ago."

ELLY: "For your birthday?"

EMERALDA: "Emeralda not know why. But Kim looked so happy."

  LAST SERVICE BULLETIN
  All runs cancelled.
  Crew on site: go to the
  nearest shelter.
```

### Maintenance robot, first meeting
`field_397_subway_end.authored.json` block 3 · 1 → 2 pages

```text
ELLY: "Oh... You're still working?"

EMERALDA: "Kim had robots like this! ...Emeralda think so."
```

### Pressure-lock duty log
`field_363_zeboim_service_junction.authored.json` block 4 · 7 → 3 pages

```text
  PRESSURE-LOCK STATION
  ARCHIVED DUTY LOG
  Shift change suspended.
  Lock: sealed.

  Night crew is still in the
  vestibule. Command won't
  answer. Please let them
  out. - Duty officer

  No later entry stored.
```

### Personnel desk notice
`field_377_inner_access.authored.json` block 4 · 4 → 2 pages

```text
  PERSONNEL DESK
  STORED SHIFT NOTICE
  Clock in before reporting to
  your section. Never leave a
  live console unattended.

  SUPERVISOR'S NOTE
  Do not lend access badges.
  Yes, Aron. That means you.
```

### Service hub directory
`field_372_service_hub.authored.json` block 0 · 2 → 3 pages

```text
ELLY: "A directory. Control and Research is west. Materials Storage is under the east wing."

EMERALDA: "And that way?"

ELLY: "Archive Console D, then Central Gate. Central Control is somewhere past it."
```

### Service hub, Central Gate requirements
`field_372_service_hub.authored.json` block 1 · 2 → 2 pages

```text
ELLY: "Central Gate needs two power supplies: the auxiliary grid and the accelerator banks."

ELLY: "Past the gate there's an authorization station. The old records here might tell us what it wants."
```

### Directive clue (always shown)
`field_373_control_research_annex.authored.json` block 2 · 2 → 2 pages

```text
  EMERGENCY DIRECTIVE 0320
  Launch authorization number.

  Enter this number at the
  Defense Archive terminal,
  beyond Central Gate.
```

### Full record (optional)
`field_373_control_research_annex.authored.json` block 0 · 8 → 4 pages

```text
  CONTROL AND RESEARCH
  CIRCUIT DIRECTORY
  Floor controls: auxiliary
  grid. Accelerator power is
  separate: Archive Console D.

  MAINTENANCE RECORD / 6081
  Connection lost for eleven
  minutes. Guidance stayed
  powered.

  DIRECTIVE 0320 / REVISED
  If contact is lost, a
  pending launch order
  proceeds. Recall only.

  ARON / SYSTEMS
  So if the line drops, the
  banks fire on their own?
  Who signed this?
```

### Auxiliary power floor controls
`field_373_control_research_annex.authored.json` block 1 · 3 → 2 pages

```text
  AUXILIARY GRID
  Manual bypass accepted.
  Central Gate auxiliary
  supply: ready.

  Accelerator supply is
  controlled separately at
  Archive Console D.
```

### Code clue (always shown)
`field_374_storage_annex.authored.json` block 9 · 2 → 2 pages

```text
  LAUNCH CREDENTIAL REGISTER
  Directive 0320
  A-2  B-5  C-8  D-4

  At the Defense Archive
  terminal, enter 0320 first.
  Then enter each code on its
  own.
```

### Full transfer record (optional)
`field_374_storage_annex.authored.json` block 8 · 13 → 5 pages

```text
  MATERIALS CONTROL
  TRANSFER RECORD / 6079
  Weather satellite: removed
  from the launch queue.

  Replacement: nuclear
  warheads, for Strategic
  Command. Ordered by the
  Adviser's Office.
  Initialed: M.H.

  CODE HOLDERS / 09:10
  One code per office. Mara
  (Payload Safety) marked
  absent. Her code handed to
  Strategic Command.

  ATTACHED / MARA
  I was at my post at 09:10.
  I authorized no one.
  Correct this record.

  Correction request: closed.
  Received and closed in the
  same minute.
```

### Central Gate, auxiliary power missing
`field_384_launch_support.authored.json` block 0 · 3 → 2 pages

```text
  CENTRAL GATE
  Opening inhibited.
  Auxiliary supply: none.

  Restore it at the Control
  and Research floor controls.
  Accelerator power is also
  required.
```

### Central Gate, accelerator power missing
`field_384_launch_support.authored.json` block 1 · 3 → 2 pages

```text
  CENTRAL GATE
  Opening inhibited.
  Accelerator supply: none.

  Restore it at Archive
  Console D. Auxiliary power
  is also required.
```

### Payload test station
`field_366_archive_annex.authored.json` block 0 · 5 → 3 pages

```text
  PAYLOAD TEST STATION
  ARCHIVED TEST / 6078
  Bank Two: satellite cradle
  Test load: inert casing
  Result: good fit.

  ARON / SYSTEMS
  Nobody will tell me what
  goes in this casing. No
  specs, no launch.

  REQUEST AMENDED
  Payload: nuclear warhead.
  Referred to Payload Safety.
```

### Conversion work order
`field_366_archive_annex.authored.json` block 1 · 5 → 3 pages

```text
  LAUNCH EQUIPMENT DESK
  ARCHIVED WORK ORDER / 6079
  Bank Two: remove satellite
  cradle. Install MC-4
  nuclear warhead cradle.

  COMPLETED
  Satellite cradle sent to
  Civil Payload Stores.
  Instrument leads: missing.

  ARON / SYSTEMS
  Not lost. I kept them.
  That satellite is going to
  fly someday.
```

### Archive Console D (accelerator)
`field_368_archive_annex.authored.json` block 0 · 3 → 2 pages

```text
  ARCHIVE CONSOLE D
  ACCELERATOR INTERLOCK
  Bank test accepted.
  Accelerator supply restored.

  CENTRAL GATE
  Accelerator power requirement
  satisfied.
```

### Accelerator service log
`field_368_archive_annex.authored.json` block 1 · 7 → 3 pages

```text
  ACCELERATOR SERVICE RECORD
  ARCHIVED SHIFT LOG / 6081
  OPERATOR: ARON
  Bank Two hit its thermal
  limit on recharge.

  Command wants the banks
  ready at all times. That
  means bypassing the thermal
  cutoff. Bypass fitted by
  Aron.

  ARON / TO: LENA
  I told them it's ready. I
  don't want to find out how
  long it stays that way.
```

### Guidance files
`field_369_archive_annex.authored.json` block 0 · 6 → 2 pages

```text
  GUIDANCE DATA STATION
  ARCHIVED FILE INDEX / 6079
  Satellite orbits: archived.
  Nuclear target tables:
  loaded for testing.

  LENA / GUIDANCE
  The target tables reuse the
  satellite flight numbers.
  The screen says 'satellite.'
  It isn't.
```

### Guidance handover
`field_369_archive_annex.authored.json` block 1 · 6 → 3 pages

```text
  GUIDANCE CONTROL DESK
  ARCHIVED HANDOVER / 6081
  Bank Two: display replaced,
  retested. Bank Four: not
  checked since the outage.

  COMMAND REQUEST
  Report both banks ready.

  LENA / GUIDANCE
  No. Bank Four stays off the
  report until someone checks
  it.
```

### Standby generators
`field_370_archive_annex.authored.json` block 0 · 6 → 3 pages

```text
  AUXILIARY POWER STATION
  ARCHIVED INSPECTION / 6081
  Two standby generators
  tested. Both good. Packed
  with cables and fuel lines.

  DESTINATION:
  CAPITAL CLINICS
  Ready for collection.

  Clinic crew: check the cable
  crate too. The units are
  useless without it.
```

### Generator dispatch
`field_370_archive_annex.authored.json` block 1 · 6 → 3 pages

```text
  EQUIPMENT DISPATCH DESK
  ARCHIVED TRANSFER / 6081
  Medical Bureau request:
  release both generators to
  the capital's clinics.

  Transfer cancelled by
  Command. Units kept for
  control-room backup. Clinic
  crew left with nothing.

  MARA / PAYLOAD SAFETY
  The reply says 'equipment
  unavailable.' It was
  available. Fix the reply.
```

### Payload safety inspection
`field_371_archive_annex.authored.json` block 0 · 8 → 3 pages

```text
  PAYLOAD SAFETY STATION
  ARCHIVED INSPECTION / 6079
  INSPECTOR: MARA
  A loaded cradle was moved
  with a tech still behind it.

  The operator saw the cradle
  on his monitor. He didn't
  see the man.

  New rule: the loading crew
  keeps the movement key until
  they're clear. No camera
  checks. - Mara
```

### Loading-area access register
`field_371_archive_annex.authored.json` block 1 · 6 → 3 pages

```text
  PERSONNEL ACCESS DESK
  ARCHIVED REGISTER / 6081
  Strategic loading area:
  civil passes no longer
  valid.

  ENTRY REFUSED
  Lena / Guidance
  Reason given: recover
  satellite equipment.

  DESK NOTE
  It's her equipment. Stores
  says so. Asked Command.
  No reply.
```

### Final shift, and Mira
`field_724_archive_annex.authored.json` block 0 · 8 → 7 pages

```text
  LAUNCH DUTY STATION
  ARCHIVED FINAL SHIFT / 6083
  OPERATOR: ARON
  Release order received. Bank
  Four open. Abort refused.

  ARON / TO: LENA
  Mira's in Shelter Four. Go
  to her. Stay with her. Don't
  come back for me.

  UNSENT / LENA
  Mira, it's Mom. Are you
  there? Please answer.
  TRANSMISSION LOST

EMERALDA: "Did Mira's mom find her?"

ELLY: "I don't know..."

EMERALDA: "Emeralda think yes. Waiting alone in the dark is too sad."

ELLY: "...Yes. I think so too."
```

### Recall record
`field_724_archive_annex.authored.json` block 1 · 2 → 2 pages

```text
  LAUNCH CONTROL DESK
  ARCHIVED RECALL RECORD / 6083
  Directive 0320
  Recall requested by Aron.
  Executive Office: denied.

  Strategic release confirmed.
  Command link lost.
  Reserve magazines sealed.
```

### Civil payload stores
`field_385_storage_treasure_annex.authored.json` block 2 · 7 → 4 pages

```text
  CIVIL PAYLOAD STORES
  ARCHIVED RECORD / 6078
  Survey Satellite Three:
  instruments packed. Good
  condition.

  LENA / TO: ARON
  Mira wants to know what the
  satellite will see up there.
  Now she wants to watch it
  launch.

  ARON / TO: LENA
  Tell her Dad's saving her a
  seat. Front row.

  STOCK UPDATE / 6079
  Satellite cradle returned
  from Bank Two. Instrument
  leads: missing. No launch
  date.
```

### Strategic payload stores
`field_386_storage_treasure_annex.authored.json` block 2 · 7 → 4 pages

```text
  STRATEGIC PAYLOAD STORES
  ARCHIVED RECEIPT / 6079
  Received: MC-4 nuclear
  warhead cradle, for Bank
  Two.

  SAFETY REVIEW / MARA
  It fits. I won't certify it.
  Bank Two was built for
  satellites, not this.

  TRANSFER RECORD
  Issued to Bank Two under
  alternate approval. Safety
  refusal filed.

  STORES NOTE
  The civil cradle came back
  in the MC-4 crate. Someone
  fix the label.
```

### Authorization already accepted
`field_394_defense_archive.authored.json` block 3 · 3 → 2 pages

```text
  LAUNCH AUTHORIZATION
  Directive 0320 accepted.
  All four codes verified.

  Defense Bay lift: unlocked.
  Use the lift on the north
  wall.
```

### Authorization succeeds
`field_394_defense_archive.authored.json` block 6 · 4 → 4 pages

```text
  DIRECTIVE 0320 ACCEPTED
  A-2 B-5 C-8 D-4
  AUTHORITY VERIFIED

  North-wall lift unlocked.
  Custodian defense: active.

EMERALDA: "Custodian? ...Like a guard?"

ELLY: "Something down there is still guarding this place. Let's get ready first."
```

### Code error
`field_394_defense_archive.authored.json` block 7 · 2 → 2 pages

```text
  CODE ERROR
  One or more entries are
  incorrect.

  Enter 0320 first. Then each
  code from A to D, one at a
  time.
```

### Defense Bay lift, locked
`field_394_defense_archive.authored.json` block 9 · 2 → 1 pages

```text
  DEFENSE BAY LIFT
  Access locked.
  Authorize at the wall
  console.
```

### West bulkhead, locked
`field_394_defense_archive.authored.json` block 10 · 2 → 1 pages

```text
  WEST BULKHEAD
  Local release required.
  Custodian defense must be
  shut down first.
```

### Civil defense briefing
`field_394_defense_archive.authored.json` block 16 · 2 → 2 pages

```text
  CIVIL DEFENSE
  SAVED DIRECTOR'S BRIEFING
  Adviser's Office requests
  higher military readiness.

  Shelter capacity is
  unchanged. Director's note:
  more missiles, no more
  shelters.
```

### Defense Bay notice
`field_394_defense_archive.authored.json` block 18 · 4 → 2 pages

```text
  DEFENSE BAY
  Unlock the north lift at
  the wall console.

  The Custodian guards the
  bay. The west bulkhead stays
  locked while it is active.
```

### Bulkhead safety report (optional)
`field_394_defense_archive.authored.json` block 19 · 6 → 3 pages

```text
  CIVIL DEFENSE REVIEW
  This bulkhead protects the
  magazines. It is not a
  public shelter.

  STRATEGIC MODEL
  Any first strike ends in a
  full nuclear exchange.
  Projected civilian survival:
  too low to recover.

  DISPOSITION
  Readiness increased.
  Report withheld from the
  public.
```

### Directive 0320 control
`field_394_defense_archive.authored.json` block 20 · 5 → 3 pages

```text
  LAUNCH ORDER CONTROL
  DIRECTIVE 0320: ACTIVE
  Central Command: no contact.
  Recall: not received.

  REVISION / 6081
  Old rule: if contact is
  lost, hold the launch.
  New rule: launch unless
  recalled.

  Revised by: the Prime
  Minister's Adviser.
  Initialed: M.H.
  Expiration clause removed.
  No review date.
```

### Release record
`field_394_defense_archive.authored.json` block 21 · 7 → 4 pages

```text
  LAUNCH DUTY REGISTER
  SAVED RELEASE RECORD
  Authorized by: Facility
  Director. Signature valid.

  Supporting orders: access,
  safety waivers, the 0320
  revision. All routed through
  the Adviser's Office.

  Adviser's signature on
  release: none.

  QUERY / MARA
  Who signed my safety waiver?
  It came from the Adviser's
  Office. Answer me.
```

### Finding the video disk
`field_394_defense_archive.authored.json` block 22 · 2 → 1 pages

```text
ELLY: "A video disk... This one looks intact. The computer on the right might play it."
```

### Guardian appears
`field_260_goliath_factory_hall.authored.json` block 3 · 6 → 5 pages (7 from V180, which adds the battle-mechanic hints)

```text
ELLY: "Our Gears! Citan got them in."

EMERALDA: "Crescens!"

  GUARDIAN CONTROL
  Presently: intruders in bay.
  Custodian frame deploying.
  Self-repair: online.            (V180)
  Rail capacitors: charging.      (V180)

ELLY: "It can repair itself. We have to hit hard and not let up."   (V180)

EMERALDA: "Emeralda hears it charging. When it goes quiet, big hit comes!"   (V180)

ELLY: "Emeralda, to Crescens! Now!"

EMERALDA: "Emeralda first! Hurry, Elly!"
```

### After the Guardian
`field_260_goliath_factory_hall.authored.json` block 4 · 7 → 5 pages

```text
ELLY: "Emeralda! Are you hurt?"

EMERALDA: "Emeralda fine! Told you. Elly okay?"

  Custodian core offline.
  West bulkhead release
  enabled.

ELLY: "I'm fine. The bulkhead control is upstairs."

ELLY: "The Gears won't fit up there. We'll come back for them after the launch."
```

### Gear recovery after the launch
`field_260_goliath_factory_hall.authored.json` block 7 · 2 → 2 pages

```text
EMERALDA: "Elly! Emeralda want to tell Fei everything!"

ELLY: "Me too. Come on. Citan's gone on ahead."
```

### Magazine 1
`field_673_silo_vault_1.authored.json` block 0 · 4 → 3 pages

```text
  RESERVE MAGAZINE 01 / 05
  STORAGE INVENTORY
  Nuclear missiles, rockets.
  Target link: none.

ELLY: "Missiles... and look at the size of those rockets."

EMERALDA: "So many... Who were they all for?"
```

### Magazine 2
`field_673_silo_vault_2.authored.json` block 0 · 4 → 2 pages

```text
  RESERVE MAGAZINE 02 / 05
  PAYLOAD HANDLING NOTICE
  Leave loaded rockets in
  their cradles.

  DISPATCH RECORD / 6083
  Battery release confirmed.
  Counterstrikes detected.
  End of record.
```

### Magazine 3
`field_673_silo_vault_3.authored.json` block 0 · 5 → 4 pages

```text
  RESERVE MAGAZINE 03 / 05
  TARGETING LINK:
  DISCONNECTED
  Storage cradles: powered.

  ARON / MAINTENANCE
  Target link cut by hand.
  Leave it cut, whatever
  they order.

ELLY: "The cradles still have power. Don't touch them, Emeralda."

EMERALDA: "Emeralda not a baby!"
```

### Magazine 4
`field_673_silo_vault_4.authored.json` block 0 · 3 → 3 pages

```text
  RESERVE MAGAZINE 04 / 05
  COMMUNICATIONS RECORD
  Calling Central Command...
  No answer.

  Calling Shelter Four...
  No answer.

  Recording ended when the
  power failed.
```

### Magazine 5
`field_673_silo_vault_5.authored.json` block 0 · 2 → 5 pages

```text
  RESERVE MAGAZINE 05 / 05
  Target data: lost.
  Central Control: north
  exit.

ELLY: "In the dark like this... they look like tombstones."

EMERALDA: "Elly...? Elly sad?"

ELLY: "I'm all right. It's just so lonely here."

ELLY: "Still... those rockets could fly again someday. For something better."
```

### Capsule connected (before the memory)
`field_369_archive_control.authored.json` block 12 · 6 → 5 pages

```text
  NANOMACHINE CAPSULE SECURED
  Payload link established.
  Magnetic banks ready.

EMERALDA: "Little machines in there... Like Emeralda?"

ELLY: "In a way. These ones will free everyone from the Limiter."

ELLY: "But the guidance keeps drifting. If we launch now, we could lose the capsule."

ELLY: "Citan should be here soon. Let's wait for him."
```

### Citan arrives; the launch
`field_369_archive_control.authored.json` block 35 · 8 → 15 pages

```text
CITAN: "My apologies, both of you. I came as quickly as I could."

ELLY: "Citan! The capsule's connected, but the guidance won't hold steady."

CITAN: "Let me see... Yes, I can adjust it from here."

  CAPSULE PROGRAM CHECK
  Routines on manifest: 212
  Routines loaded: 213
  Guidance: corrected.

CITAN: "...Hm."

ELLY: "Citan? What is it?"

CITAN: "...It's nothing. Elly, will you take the launch controls?"

ELLY: "...I'm ready."

  LAUNCH SEQUENCE ARMED
  Magnetic banks synchronized.
  Capsule ascent ready.
  Accelerator charging.

CITAN: "There. The course is holding. Now, Elly!"

ELLY: "Please... let it reach everyone."

EMERALDA: "Go! Fly far!"

NARRATION:ELLY: "The capsule climbed through the clouds above Zeboim, and was gone."

NARRATION:ELLY: "Soon the Limiter would fall away from everyone on the surface."

NARRATION:ELLY: "That was all we wanted."
```
