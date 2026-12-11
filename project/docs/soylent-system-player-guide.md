# Soylent System V241 — player guide

Launch `PLAY_SOYLENT_SYSTEM.cmd` from the project root and choose **New Game** or **Continue**. Confirm uses the PlayStation **Cross** button or its configured keyboard binding. Doors and terminals need a fresh confirm press; face a computer's front before interacting. Use `project.py status` to confirm the selected local release. The finished normal-combat build is `soylent-v241-normal-final-20261020`.

Soylent saves and savestates are separate from Mass Driver.

Combat uses normal enemy HP. Security Cubes announce changes to their physical and Ether defenses; choose attacks accordingly. Recover HP and EP at the Ward before the final battle. The Quarantine keycard room contains no patient or doctor.

## Route and objectives

1. **Intake Reception and Classification Archive.** Register a cover identity at the Archive. Return to reception and wait for that alias to be called, then follow the physician to the clinic.
2. **Clinic.** Continue speaking with the physician as Fei refuses the procedure. The confrontation leads to the security battle and the Security keycard. The physician leaves; you can return to Intake.
3. **Examination rooms.** Use the terminal in the unoccupied authorization room and choose to take the **Quarantine keycard**. It is separate from the Security keycard. Other occupied rooms offer optional patient records and staff notes.
4. **Quarantine Diagnostics.** Select biological readings at the four pods, then submit at the east door. Each interaction toggles that reading; the message states its resulting status. Unsubmitted readings reset if you leave. An accepted diagnosis stays complete.
5. **Service Manifold and its annexes.** Security Cubes patrol the Service Manifold; ordinary **Escape** is available. Visit the Organic Resonance Annex for the five-tone pattern, then enter the directions at the Service Manifold's input panel. Use the scanner in the Clinical Interface Scanner Annex to arm the living-subject cutoff. The decommissioned deep-service shaft is closed; its panel includes a **Service directory**.
6. **Stabilization Ward.** The production control offers entry, HP/EP recovery, saving, a **Clearance report**, and **Next objective**. The report identifies missing authorizations; Next objective gives one task based on current progress. Reading clues alone does not grant their corresponding clearance.
7. **Molecular Sorting.** Follow the maintenance catwalk and set all three feeds. Controls show their current setting; **Review instructions** explains the choices. Confirm at the forward exit. Leaving another way cancels unconfirmed settings. Completed rooms stay solved and the conveyor material stops moving.
8. **M-Project Core and Meld Containment.** Use the Core's menu to configure **Fusion**, **Pattern**, and **Containment**, then choose **Continue** to confirm. **Return** discards unconfirmed settings. Finish the containment-chamber exchange, then choose **Continue** toward Generation Hall or **Return** to the Core. These chambers use fixed views and menu controls.
9. **Generation Hall.** Save on the illuminated entrance landing. Approach the nearby containment rim to begin the Sufal confrontation. Win the battle and finish the restored story sequence and **PRODUCTION SHUTDOWN COMPLETE** acknowledgement. Follow the ramp back to the outer walkway, save your progress, then use the emergency return to revisit the wards and survivors. One occupied treatment-room physician has an optional care-planning conversation with Citan. The local line stays shut down.

## Puzzle solutions

| Puzzle | Solution |
|---|---|
| Quarantine | **Include** Genome, Limiter and Nanomachines. **Exclude** Caste Index. Use the east door to submit. |
| Organic Resonance | **Up, Down, Up, Left, Right.** Enter this at the Service Manifold input panel after hearing the annex clue. |
| Sorting feed A — living tissue | **Stasis assay** |
| Sorting feed B — nanomachine medium | **Reclamation drain** |
| Sorting feed C — unstable Meld | **Containment return** |
| Core — Fusion / Pattern / Containment | **OFF / OFF / ON** |

The Sorting and Core clues also appear in the optional staff memoranda. Security patrols stop after the local shutdown.

The original memoranda remain readable after shutdown. **Current status** at the occupied clinic terminals is a separate option, reporting whether transfers remain active or have halted.

## Saving and updates

Use the native save menu at the Stabilization Ward or Generation Hall. Recovery at the Ward restores character HP and EP. New Generation saves resume at its entrance landing; shutdown and survivor positions persist after Continue. Earlier cards keep their saved arrival until you make a new save in this build. Completion is awarded after the story sequence and shutdown acknowledgement close; the save control remains usable afterward.

Restart the launcher when switching builds. An emulator savestate can retain a room's old loaded scripts until you leave and enter it again. A savestate made during battle can retain old enemy HP. This release does not edit your memory cards or savestates.
