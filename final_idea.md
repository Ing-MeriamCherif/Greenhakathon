## Reformulated pitch

**Name idea: "CoastEye: the eyes of coastal cleaning"**

**Problem:** our coasts are cleaned blindly. Machines sieve whole beaches and carry away the sand and the Posidonia that protect us from erosion. Rocks and shallow water, where machines can't go, stay dirty.

**Solution:** our AI looks at the coast from a drone and decides for each zone:
1. **Litter on open sand → the machine** cleans only where there's litter.
2. **Litter on rocks and in shallow water → a human crew** gets a GPS pick list.
3. **Posidonia → protected.** Living meadows are never touched. Dead piles stay as a natural shield, and we remove only the plastic trapped inside.
4. **Piles that must move anyway → recovered, not wasted.** They're cleaned and reused as compost or insulation, or sold to buyers like NeptuTherm in Germany.

**Who pays:**
- **Hotels and resorts:** a cleaner beach that stays protected, with proof for tour operators like TUI.
- **Beach-cleaning machine and robot makers:** they license our vision to make their machines smart.
- **Posidonia buyers:** for material that had to be moved anyway.

**Investors:**
- BlueInvest Africa (EU), where a Tunisian company won in 2025.
- Flat6Labs Tunis.
- Blue-economy and impact funds. The model to cite: John Deere bought Blue River, whose technology became See & Spray, the camera that tells a farm machine where to act.

**One-line pitch:**
> "We give coastal cleaning its eyes: the machine cleans the sand, humans clean the rocks, and the Posidonia that protects us stays."

**For the 23 hours, build:**
- The litter detector.
- The sand/rock/water/Posidonia segmentation, with Posidonia masks you label yourselves using SAM.
- A map that colours each zone: machine, human, protect, recover.

Keep the robot integration and the selling to Germany as slides, not code.
