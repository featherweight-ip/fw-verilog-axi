# fw-verilog-axi plan: AXI protocol kits for analysis, and deeper analysis of verilog-axi

Plan, 2026-12-07. This is the tracking file for the runner. Keep the §0 status table, the
"Resume here" line and the §9 notes current after every step. A fresh session should be able
to resume from this file alone.

Starting point: `fw-hdl-analysis` `docs/analysis/verilog-axi.md` (fw-hdl, branch
`mballance/analysis`, a165d17). Its "Protocol kits" and "Handoff to fw-verilog-axi" sections
are the brief. Read it first. After A0 it is at
`packages/fw-hdl/docs/analysis/verilog-axi.md`.

## User benefit

Today `fw-hdl-analyze` reads an AXI design as if it knew nothing about AXI, and gets the ports
backwards:
- every AXI master port is a `pin_interface` (timed by an external spec);
- a flat module like `axi_cdma` has no boundaries at all;
- one AXI port becomes one opaque boundary that bundles five channels;
- the AXI-Stream FIFO in `axi_dma_rd` is reported as six FIFOs.

With a protocol kit the tool knows what the spec already says:
- **Ports:** `axi_dma`'s ports are 11 typed, latency-insensitive channels:
  - 5 AXI4 channels;
  - 2 AXI4-Stream data streams;
  - 4 generic valid/ready descriptor and status channels.
- **Facts:** the spec facts (payload held while `valid && !ready`, B after AW and the last W,
  per-ID order) go into the contract already confirmed, `by: protocol:axi4`. Their SVA comes
  from the same kit that runs in simulation and formal.
- **Focus:** the analysis spends its findings inside the blocks (FIFO read ports, burst
  arithmetic, FSM comb blocks), where the remaining opportunities are.

The same kit serves fw-proto-axi's DV users and the fw-verilog-ethernet packet, which needs an
AXI4-Stream kit (its step E2a).

## §0 Status

| Step | What | State |
|---|---|---|
| A0 | Environment: `ivpm update -d dev`, editable installs, branches, baselines | done: analysis 202 pass/1 skip; fw-proto-axi `tests` 14/14, `ip` 1/1, `fv-prove` 1/1 (§9) |
| A1 | Reproduce the analysis baseline on the pinned reference (dataset records identical) | done: 30/30 records (15 tops x baseline, composed-guards) byte-identical (§9) |
| K1 | Kit data inventory: what the analysis needs, and where the SV core already holds it; annotation set and descriptor schema **[owner checkpoint]** | done: signed off 2026-12-08 (§6 #4-7); valid-only rv variant fw-hdl 4c97509 |
| K2 | Generic valid/ready kit in fw-hdl-analysis: loader, port recognition, per-channel boundaries | done: fw-hdl 4410156; axi_cdma 6 port channels, axi_dma 9 (2 desc typed, 2 status valid-only = partial); 49 fp `pin_interface` gone; 210 pass (§9) |
| K3 | fw-proto-axi: annotations on the AXI4 core and rules; pyslang generator emits the descriptor | done: fw-proto-axi cdcc27b, 0e681af (`dfm run kit`, golden test); fw-hdl f4739f2 fixture generated, schema-valid; baselines pass (§9) |
| K4 | fw-hdl-analysis: AXI4 descriptor loaded; buses split into channels; spec facts in contracts | done: fw-hdl 0d2096f (buses -> channel boundaries), 7463d79 (kit facts in contracts) |
| K5 | fw-proto-axi: AXI4-Lite and AXI4-Stream cores, descriptors and checkers | done: K5a (fw-proto-axi 46f37a4), K5b (39cf06e), K5c (fw-hdl 0160cf5) |
| K6 | Kit-driven corrections: payload grouping, `pin_interface`, `axil_cdc`, `mmio_regfile` | done: K6a (§9 "K6a part 1/2"), K6b (fw-hdl b25016a), K6c (fw-hdl 155d28a), K6d triage (fw-hdl 52350f4, §9 "K6d") |
| K7 | Kit SVA against the reference RTL (simulation, plus formal on the slices) | done: K7a survey, K7b sim binds (fw-proto-axi 142dc83), K7c axi_register + axil_ram (64d4dad, 70502dd), K7d formal `fv-reg` + reg-teeth (fb2e4b8) (§9 "K7d") |
| D1 | Triage the 15 surveyed tops (`triage.yaml`) | done |
| D2 | Survey the remaining tops; parameter variants of the slices | done: D2a fw-hdl 218ec73 (20 tops); D2b fw-hdl 222b26a (per-entry `name:`, 8 param entries, `test_repo_register_slices`; 213 pass) (§9) |
| D3 | Timing reports on more tops | done: fw-hdl 0007730; 8 tops with reports, axi_adapter/axi_dp_ram recorded reasons (§9) |
| D4 | Before/after: re-run the dataset with the kits; measured version of the "What this would have changed" table | done (fw-hdl 3096fd5) |
| X1 | Write-up, doc updates in fw-hdl-analysis and fw-proto-axi, hand-back | done: fw-hdl 757a34f, 5210511; fw-proto-axi 46ab2dc; commits per repo `logs/x1-commits.md`; pushed 2026-12-08 (§9 "X1 (done)") |

State values: `todo`, `doing`, `done: <evidence>`, `blocked: <why>`, `skipped: <why>`.

Order: A0 → A1. Then K1, K2 and D1–D3 can run in any order. K1 stops for the owner, and
K3–K7 wait on its sign-off; work on K2 and D1–D3 meanwhile. Then K4 → K5 → K6 → K7 → D4 → X1.

**Resume here:** all steps done; the three `fw-verilog-axi-kits` branches are pushed to origin (list: `logs/x1-commits.md`, §9 "X1 (done)").

## §1 Ground rules for the runner

- **Repos and git (owner decision 3).** Work in three repos:
  - this repo;
  - `packages/fw-proto-axi`;
  - `packages/fw-hdl`.

  In each, create the branch `fw-verilog-axi-kits` (in fw-proto-axi from `main` 5c609f4, in
  fw-hdl from `mballance/analysis` a165d17). Commit locally at the end of each step, with a
  message that names the step. **Never push.** Never touch other packets' checkouts
  (`/packets/featherweight-ip/fw-proto-axi-new`, `/packets/featherweight-hdl/fw-hdl-analysis`).
  Read them only.
- **Other active work in fw-proto-axi.** `fw-proto-axi-new` has work that is uncommitted
  against `main`, in the `fw_proto` weaver (`ports.py`, `role_sp.sv.j2`) and in the goldens.
  Keep the K3/K5 weaver changes in new files (a new `kit` weaver and templates) where you can.
  Where you must edit shared weaver files, list each edit in §9 so the owner can merge.
- **fw-proto-axi's rule:** only `src/core` is hand-written for the protocol layer, and
  everything else is derived (`docs/overview.md`). The descriptor is derived. The new
  information goes in as annotations on SV the package already has.
- **fw-hdl-analysis rules:**
  - Records are byte-identical across runs.
  - After any tool change, re-run both variants (`baseline`, `composed-guards`) of every IP
    in the dataset (`wb_dma`, `wb_conmax`, `verilog-axi`), and explain each diff in §9.
  - The wb_dma acceptance ranking must not move. Its test is in the analysis suite.
  - Owner follow-up 4 (FSM state in `held_read` and `shared_state`) stays deferred. Do not
    change it.
- **Owner stops.** K1's sign-off, and any open question in §8 whose answer a step needs.
  Use `needs-input` with the question. Do not guess.

## §2 Starting point

- This repo: `README.md`, `LICENSE`, and the seed `ivpm.yaml`, `.envrc` and `.gitignore`
  (written 2026-12-07, not yet run).
- **Reference:** verilog-axi `516bd5dadc3365b7f9e225d2af8fe0b8d804fe53` (2025-02-27, MIT,
  deprecated upstream in favor of fpganinja/taxi; take nothing from taxi). 59 files in `rtl/`.
- **fw-proto-axi** (`main` 5c609f4) has an AXI4 core only:
  - `src/core`: the `fw_proto_axi4_defs_pkg` and `fw_proto_axi4_core_pkg` packages,
    `axi4_bundle` and `axi4_types`;
  - `src/rules`: the rule classes `axi4_rule_*`;
  - `src/checker/axi4_checker.sv`: synthesizable assertions with assume/assert switches;
  - wrapped reference IPs (`dfm run ip`): `axi_ram`, `axi_crossbar` and wb2axip `demofull`.

  It has no AXI4-Lite and no AXI4-Stream.
- **fw-hdl-analysis** (fw-hdl `analysis/`, package `fw-hdl-analysis`, CLI `fw-hdl-analyze`)
  has no protocol knowledge. Pin roles come from structure only.
  - Contracts: `emit/confirm.py` writes `boundaries[].facts` with `by:`, and `_check_by`
    restricts its values.
  - Dataset: `analysis/dataset/ips/verilog-axi/` holds 15 tops and seed triage.
  - Timing: `analysis/flows/verilog_axi/ref_reports.sh`.
- **The 11 channels on `axi_dma`'s ports** fall into three groups. The test for K2, K4 and K5
  is to type all three:

  | Group | Channels | Kit |
  |---|---|---|
  | `m_axi_*` | 5: AW, W, B, AR, R | AXI4 |
  | `m_axis_read_data_t*`, `s_axis_write_data_t*` | 2 streams | AXI4-Stream |
  | `s_axis_{read,write}_desc_*`, `m_axis_{read,write}_desc_status_*` | 4 | generic valid/ready |

  The descriptor and status channels have plain `valid`/`ready` with custom payloads, and no
  `t` prefix.

## §3 Kit data: how much, and can SV carry it?

The owner asked how much data the kit needs, and whether SV constructs and annotations can
carry it. A first read of the AXI4 core (to be checked and completed in K1) says: **little,
and nearly all of it is in the SV already.**

| The analysis needs | Already in the SV core | Gap |
|---|---|---|
| Protocol name and roles | `(* fw_proto_bundle = "axi4", fw_roles = "mgr,sub" *)` on `axi4_bundle` | none |
| Channels and their direction | bundle members `fw_rv_ch #(t::aw_t) aw` with `(* fw_fwd *)` / `(* fw_rev *)` | none |
| Handshake family | the member type `fw_rv_ch` (valid/ready) | the family's facts (hold, no wait on ready, no X out of reset) belong to fw-hdl std ready/valid, not to AXI |
| Payload fields | the structs in `axi4_types #(P)` | widths are expressions over `axi4_param_t`. Recognition needs only the names; the widths come from the pins |
| Optional fields | `(* fw_opt = "ID_W" *)` and similar | none |
| Pin naming | not in the core. It is fw-hdl's AMBA rule (`fw_extern_map.prefix()`, the pin shell `fw_pins`): prefix + channel + field, plus `valid`/`ready`, and `.upper()` | one bundle attribute, e.g. `fw_pin_fmt`, so that a non-AMBA kit (Wishbone) can differ. For AXI4-Stream the channel is `t` (`tvalid`, `tdata`) |
| Spec facts and cross-channel rules | as code: the rule classes (`axi4_rule_b_order`, `_w_burst`, `_r_burst`, `_burst_legal`, `_rv_hold`, ...) and the checker's assertions | a stable id, the channels involved, a one-line statement and the spec section on each rule class and checker block. For example `(* fw_fact = "b_after_aw_wlast", fw_channels = "aw,w,b", fw_spec = "A3.3.1" *)`, with the statement taken from the doc comment |
| Known internal shapes (register slice, burst splitter) | not protocol data | tool-side recognizers. The kit only names each channel's payload group |
| Typed channels for scaffolding | the `axi4_types` structs | none |

So the gaps are one pin-naming attribute per bundle and one fact attribute per rule or checker
block, around 15–20 for AXI4. Nothing new has to be hand-written outside the core.

The descriptor (owner decision 1) is a mechanical dump of these items. It exists so that the
analysis does not have to elaborate class-heavy SV, which needs fw-hdl's include tree, at
survey time.

K1 also checks the alternative. fw-hdl-analysis already depends on pyslang. If parsing
`src/core` needs only fw-hdl's include directories and is fast, the descriptor can be a cache
of that parse rather than its own interface. K1 records which one holds.

## §4 Steps

### A0 Environment

1. `ivpm update -d dev`, then `direnv allow`. Check that the pins hold:
   - `packages/verilog-axi` is at `516bd5d`;
   - `packages/fw-hdl` is on `mballance/analysis` at a165d17;
   - `packages/fw-proto-axi` is at 5c609f4.

   Fix `ivpm.yaml` if an entry is wrong (for example, whether `openroad-bin` comes in through
   dv-flow-liborfs as it does for fw-hdl). Record each fix in §9.
2. `pip install -e packages/fw-hdl/analysis[test]` into the ivpm venv. Check that
   `fw-hdl-analyze --help` runs.
3. Create the branch `fw-verilog-axi-kits` in all three repos (§1).
4. Baselines. Record each pass/fail count in §9, with its log under `logs/`:
   - fw-hdl-analysis: `pytest analysis/tests` (expected 192 pass, 1 skip);
   - fw-proto-axi: `dfm run tests`, `dfm run ip`, `dfm run fv-prove`. Record pre-existing
     failures as a failset; do not fix them.

Exit: all of the above recorded.

### A1 Reproduce the analysis baseline

`fw-hdl-analyze dataset run analysis/dataset/ips/verilog-axi/ip.yaml --src packages/verilog-axi`,
for both variants. Then `git diff` the records.

Exit: no diff (same tool, same inputs). If there is a diff, stop and find out why before
going on, because the D steps and K steps compare against these records.

Also set `source.package: verilog-axi` in the IP's `ip.yaml`, so that `--src` is no longer
needed under this packet.

### K1 Kit data inventory **[owner checkpoint]**

Write `docs/kit-data.md`. Complete the §3 table for AXI4, and add the same table for
AXI4-Lite, AXI4-Stream and generic valid/ready. It should contain:
- the exact annotation set: names, where each goes, and the meaning of each value;
- the descriptor schema: JSON Schema, kept in fw-hdl-analysis (the reader owns the format),
  with an example for AXI4;
- the list of AXI4 facts: id, channels, statement, spec section, and the checker property or
  rule class that carries it. Cover the checker's A3.2.1, A3.3.1, A3.4.1, A3.4.4, A5 and
  A7.2 items and the rule classes;
- the pyslang check from §3 (parse time, include dirs needed), and which option it supports;
- how the contract records a kit fact: `by: protocol:axi4#<fact-id>`, and what changes in
  `confirm.py`'s `_check_by` and the contract schema (open question Q2).

Exit: the owner signs off on the annotation set, the schema and Q2. Until then do K2 and D1–D3.

### K2 Generic valid/ready kit (the cheap first step)

This is in fw-hdl-analysis, on the K1 draft schema.
1. A kit loader, plus a hand-written `rv` descriptor. Mark it to be derived later from fw-hdl
   std `fw_rv_*`, which is not this packet's repo. It holds the name templates
   `<p>valid`/`<p>ready`/`<p>*`, with `_`-separated variants, and the family facts.
2. Port recognition. Group module ports into candidate channels by template. Report partial
   matches; do not guess.
3. A recognized channel becomes a boundary at the module's ports, typed, labeled
   `latency_insensitive` with `by: protocol:rv`. This holds for flat modules too.
4. Recognized ports never get `pin_interface`.

Tests: fixtures for a flat module and for a partial match. The wb_dma acceptance ranking must
not change.

Exit:
- `axi_cdma` has port channels where it had 0 boundaries;
- `axi_dma`'s 4 descriptor and status channels are typed;
- the dataset is re-run and its diffs explained in §9.

### K3 fw-proto-axi: annotations and the kit generator

Needs K1's sign-off.
1. Add the annotation set to `src/core` and the rule and checker sources.
2. (Changed at K1 sign-off, §6 #5.) Write a protocol-agnostic pyslang script (start from
   `logs/k1-pyslang.py`) in fw-proto-axi `fw_proto/` that emits `<proto>.kit.json` from the
   annotations, with a dfm task (`dfm run kit`).
3. Add a golden test beside the existing weaver goldens, and a schema check against
   fw-hdl-analysis's schema.

Exit:
- `dfm run kit` produces `axi4.kit.json`, valid against the schema;
- the A0 baselines still pass: the annotations change no woven output, apart from goldens
  that print attributes. Explain any golden that changes.

### K4 fw-hdl-analysis: AXI4

1. Load `axi4.kit.json`, taken from `$IVPM_PACKAGES/fw-proto-axi` or from a path.
2. Recognize buses:
   - the prefix (`m_axi_`, `s_axi_`, the `s00_axi_` families on the crossbar);
   - the role from the port directions;
   - optional fields absent or present.
3. Split each bus into its 5 channel boundaries, typed by payload.
4. Pre-confirm the spec facts in the contract, using the Q2 form.
5. Record the cross-channel rules on the bus as a group of the channel boundaries.

Checks:
- `axi_register`: 1 slave bus and 1 master bus, 5 channels each. Every slice stage found
  today maps to exactly one channel.
- `axi_dma`: `m_axi_*` gives 5 typed channels. The 4 rv channels stay as K2 left them.
- `axi_crossbar`: every `s*_axi`/`m*_axi` port recognized.

Exit: checks pass as tests, and the dataset is re-run and explained.

### K5 fw-proto-axi: AXI4-Lite and AXI4-Stream

Scope (owner decision 2): cores for analysis use. Full woven APIs, transactors, rules and
behavioral models come later.
1. **AXI4-Lite:**
   - core: defs pkg, types and bundle. It is AXI4 minus burst, ID, lock, cache, QoS and
     region, with `prot` kept;
   - annotations, and `axil4.kit.json` (or `axi4l`; pick the name in K1);
   - a checker that reuses the AXI4 checker's rv and response rules where it can.
2. **AXI4-Stream:**
   - core: one channel `t`, with optional `tkeep`, `tstrb`, `tlast`, `tid`, `tdest` and
     `tuser`;
   - annotations, the descriptor, and a checker (rv hold, and `tkeep`/`tstrb` consistency).
3. Each core must compile, and `dfm run woven` must still pass with the new packages in the
   flow. If weaving them fails on a gap in the weaver, record the gap and keep the core
   un-woven; do not change shared weaver files to force it (§1).
4. Analysis:
   - `axil_register`, `axil_crossbar` and `axil_cdc` recognize AXI4-Lite;
   - `axi_dma`'s two streams recognize AXI4-Stream, so all 11 channels are typed.
5. **Coordination.** fw-verilog-ethernet E2a expects this AXI4-Stream kit. Write its design
   up in `docs/kit-data.md` so that packet can build on it. Ask the owner (Q6) before going
   further than the analysis needs.

Exit:
- `axi4.kit.json`, the Lite and Stream descriptors, and the checkers build;
- every AXI-family port on the 15 dataset tops is recognized, or listed in §9 with the reason;
- `axi_dma` has 11 typed channels.

### K6 Kit-driven corrections

1. **Payload grouping (Q1).** One stage or FIFO per channel, not one per payload field:
   - an AXI AW slice is 1 `handshake_register` match (9 today);
   - `axi_dma_rd`'s output FIFO is 1 FIFO of an AXI-Stream beat (6 today).

   Recommended split: the kit declares each channel's payload group, and the tool folds
   matches whose registers all belong to one group. Without a kit, folding falls back to
   shared pointers or shared enables. This overlaps owner follow-up 3. Do only the
   kit-driven folding; leave `status_fifo` matching (a `_next`-style array) to that
   follow-up.
2. `axil_cdc`: the `fixed_delay` negatives no longer rule out a recognized channel. The
   channel is labeled as a CDC'd latency-insensitive channel.
3. `mmio_regfile` no longer fires on a register loaded under a decode of a kit response field
   (`save_axi_rdata_reg` under `m_axi_rresp`).
4. Update `triage.yaml`: verdicts that now hold, and rows the kit made obsolete.

Exit: each change has a fixture, the wb_dma acceptance ranking is unchanged, and the dataset
is re-run and explained.

### K7 Kit SVA against the reference

Check that the facts the kit marks "confirmed by the spec" hold on the reference RTL:
1. **Simulation.** Bind the AXI4 and Lite checkers on the existing `ip` benches (`axi_ram`,
   `axi_crossbar`). Add `axil_ram` (Lite) and `axi_register` (AXI4, all `*_REG_TYPE` values)
   as wrapped IPs, following `docs/reference-ips.md`.
2. **Formal** (`dv-flow-libformal`, sby):
   - `axi_register` and `axil_register`, with the input side assumed (`ASSUME_MGR`) and the
     output side asserted;
   - REG_TYPE 0, 1 and 2;
   - BMC, plus a proof where it closes.

Exit:
- all assertions hold, or any failure is explained (a kit bug or a reference behavior) and
  logged in §9;
- the planted-fault teeth (as in `fv-teeth`) are caught.

### D1 Triage

Label the matches on the 15 tops in `triage.yaml` (`tp`/`fp`/`unclear`, with a note). Start
with these:
- `axi_dma`: which of the 82 recurrences are real arithmetic (around 15, per the analysis
  doc);
- `axil_reg_if`: does `mmio_regfile` find the register file it is?
- `axi_fifo`, `axi_ram`, `axi_vfifo_raw`, `axi_adapter` (nothing matched).

Run `dataset summary`. Exit: every match on the slices, `axi_dma`, `axil_reg_if` and
`axi_fifo` has a verdict.

### D2 More tops and parameter variants

1. Add the tops not yet surveyed to `ip.yaml`. Leaf tops as well as wrappers:
   - AXI4: `axi_dma_rd`, `axi_dma_wr`, `axi_cdma_desc_mux`, `axi_dma_desc_mux`,
     `axi_ram_{rd,wr,wr_rd}_if`, `axi_fifo_{rd,wr}`, `axi_vfifo`, `axi_vfifo_{enc,dec}`,
     `axi_axil_adapter`;
   - AXI4-Lite: `axil_ram`, `axil_dp_ram`, `axil_adapter`, `axil_reg_if_{rd,wr}`;
   - others: `arbiter`, `priority_encoder`.

   Record survey failures in §9.
2. Parameter variants, if `ip.yaml` supports per-top parameters. If it does not, add that to
   the tool in a small, tested change:
   - `axi_register` and `axil_register` with every `*_REG_TYPE` at 0, 1 and 2. Expected: 0
     matches all bypass, 1 all simple, 2 all skid;
   - `axi_dma` with `AXIS_LAST_ENABLE=0` and `ENABLE_UNALIGNED=1`.

Exit: the new records and the variant expectations are tests or checked records.

### D3 Timing on more tops

Run `ref_reports.sh` on these tops:
- `axi_cdma`, `axi_fifo`, `axi_ram`, `axi_dp_ram`;
- `axi_register` and `axil_register` (at REG_TYPE 2);
- `axil_reg_if`, `axil_ram`.

Store the reports under `dataset/ips/verilog-axi/reports/` (gzip), with provenance, and
re-run the survey with them.

`axi_crossbar` and `axi_adapter` do not elaborate in yosys-slang (owner follow-up 5). Spend
at most a short investigation on a flag or a define that gets past the initial-block checks.
Do not patch the reference. If that fails, record it and move on: the follow-up stays with
fw-hdl-analysis.

Exit: every top in the list has reports or a recorded reason, and §9 has a table of WNS, area
and flops, with where the worst paths start, per top.

### D4 Before and after

Re-run every verilog-axi top with the kits, and run `dataset summary`. Write
`docs/kit-results.md`. It contains the analysis doc's "What this would have changed here"
table as measured: each row has the before, the after, and the evidence (record key or
test). Note what the kit did not fix, which is tool work: block-granular recurrence and timing
attribution (follow-ups 1 and 2).

### X1 Write-up and hand-back

- In fw-hdl (branch): add a section to `docs/analysis/verilog-axi.md` on kits as built,
  pointing to `docs/kit-results.md`, and update the dataset README.
- In fw-proto-axi (branch): add a "Kit descriptor" section to `docs/overview.md` and
  `docs/writing-a-protocol-package.md` (annotations, the weaver, the Lite and Stream cores).
- In this repo: write the final status and the list of commits per repo for the owner to
  push. Then `needs-input` for review.

## §5 Out of scope (unless the owner adds it)

- Owner follow-ups 1–5 in fw-hdl-analysis:
  - register-granular recurrence;
  - timing attribution;
  - `status_fifo` matching;
  - FSM state in `held_read` and `shared_state` (deferred by the owner);
  - the crossbar elaboration beyond D3's short look.
- Full AXI4-Lite and AXI4-Stream kits (woven APIs, transactors, rules, behavioral models).
- A Wishbone kit, which the analysis doc names as the natural second kit.
- Re-implementing any verilog-axi block in fw-hdl.

## §6 Decisions (owner)

| # | Decision | Date |
|---|---|---|
| 1 | Use a descriptor derived from the SV core ("fine for a start"). The owner asked how much data it needs and whether SV constructs and annotations can carry it. §3 answers this, and K1 confirms the answer | 2026-12-07 |
| 2 | Scope: AXI4-Lite and AXI4-Stream cores in fw-proto-axi for analysis use. Full kits come later | 2026-12-07 |
| 3 | Code changes go into ivpm checkouts in `packages/`, on branch `fw-verilog-axi-kits` in each repo, committed locally and never pushed | 2026-12-07 |
| 4 | K1 sign-off: the annotation set (`docs/kit-data.md` §2.5) and the draft descriptor schema (`kit.schema.json`) accepted as drafted | 2026-12-08 |
| 5 | The descriptor is generated by a small Python (pyslang) script reading the annotated SV, not an SV-side `kit` weaver (K3 changed to match) | 2026-12-08 |
| 6 | Q2: kit facts go into contracts as `by: protocol:<kit>#<fact-id>` with `kit_rev` (kit-data.md §6); confirm CLI stays designer-only | 2026-12-08 |
| 7 | A valid without a ready is an rv channel of variant `valid_only` (receiver always ready), not a partial match. Done: fw-hdl 4c97509 | 2026-12-08 |

## §7 Owner checkpoints

- **K1:** the annotation set, the descriptor schema and the contract `by:` form (Q2).
- **X1:** review the branches before pushing.

## §8 Open questions

- **Q1.** Does payload grouping belong in the kit or in the tool's folding? The
  recommendation is both: the kit declares the groups and the tool folds by them (K6).
- **Q2.** How is a kit fact recorded in a contract? The recommendation is
  `by: protocol:<kit>#<fact-id>`, with the SVA reference in `assertion`. It is settled at K1.
- **Q3.** Should the generic valid/ready descriptor eventually be derived from fw-hdl std
  (`fw_rv_*`) by the same weaver moved into fw-hdl? Not needed in this packet.
- **Q4.** The kit weaver lives in `fw_proto/`, which is meant to move to fw-hdl. Is that the
  right home for now? It is assumed yes.
- **Q5.** fw-proto-axi-new's uncommitted weaver changes and this branch have to be merged by
  the owner. The §9 notes list the shared files touched.
- **Q6.** Should the AXI4-Stream core be built further for fw-verilog-ethernet E2a in this
  packet, or there?

## §9 Notes (newest last)

- 2026-12-07: plan written. Seeded `ivpm.yaml` (verilog-axi pinned to 516bd5d; fw-proto-axi
  `main`; fw-hdl `mballance/analysis`; liborfs, sky130 PDK, yosys, verilator), `.envrc`
  (from fw-wb-dma-setup) and `.gitignore` (`/packages`, `rundir/`). `ivpm update` has not been
  run yet: that is A0.
- 2026-12-07 (A0, part 1):
  - `ivpm update -d dev` ok (`logs/a0-ivpm-update.log`). No `ivpm` on PATH before the
    first update; it was run with another packet's `ivpm` binary (2.44.0), read-only use.
    Afterwards `packages/python/bin/ivpm` exists. Pins hold: verilog-axi 516bd5d, fw-hdl
    `mballance/analysis` a165d17, fw-proto-axi `main` 5c609f4. `openroad-bin` and the sky130
    PDK came in; no `ivpm.yaml` fix needed.
  - `uv pip install -e packages/fw-hdl/analysis[test]` ok; `fw-hdl-analyze --help` runs.
    The liborfs sub-packages (`dv-flow-liborfs`, `-sky130hd`) are not installed by ivpm:
    `uv pip install --no-deps -e` them by hand (not `--offline`: it fails).
  - Branch `fw-verilog-axi-kits` created in this repo, fw-hdl and fw-proto-axi.
  - fw-hdl-analysis tests look for the reference IPs under fw-hdl's own `packages/`.
    Symlinks `packages/fw-hdl/packages/{wb_dma,wb_conmax,verilog-axi}` → `../../<ip>`
    (git-ignored there). Without them 56 tests skip.
  - `test_reports_parse.py::test_orfs_report_log` failed: its fixture
    `analysis/tests/fixtures/reports/wb_dma/orfs_ref/1_report.log` was never committed
    (fw-hdl's `.gitignore` has `*.log`). Copied from the fw-hdl-analysis packet's tree
    (read-only) and force-added: fw-hdl commit 6ab8a8d on `fw-verilog-axi-kits`. **Owner:
    the same fix is needed on `mballance/analysis`.**
  - Analysis baseline: **202 passed, 1 skipped** (plan said 192/1; the suite has grown).
    Log `logs/a0-pytest-analysis.log`. Run under `direnv exec .`.
  - **fw-proto-axi baselines blocked.** fw-proto-axi 5c609f4 is built on the *old* fw-hdl
    SV library (`fw-hdl.hdl.rv-src`, python `fw.hdl.dfm_ext` with `fw.hdl.spl.*`).
    fw-hdl `main` moved that library to branch `legacy` (2df9eb9, "Move the old front end
    to branch `legacy`"; `legacy` = b190e3e); `mballance/analysis` is on the new layout. So
    fw-proto-axi `main` does not load against fw-hdl `main` either (fw-proto-axi-new still
    has the pre-move fd1d7e4). Tried: a worktree `packages/fw-hdl-legacy` (detached at
    b190e3e) and a package map `packages/fw-proto-axi/packages/dv-flow-package-map.yaml`
    pointing `fw-hdl` at it: the SV tasks resolve, but dfm still fails on
    `fw.hdl.spl.Integrate/Partition`, `synth.xls.Codegen`, `zuspec.xls.Signature`
    (python plugins from the old `fw_hdl` package, `dv-flow-libsynth`, `zuspec-be-xls`; the
    venv has the new `fw_hdl`). Next: a second ivpm environment for fw-proto-axi (its own
    venv, fw-hdl at `legacy`), see the memento. This also bears on K3/K5: fw-proto-axi's
    weaver work runs against old fw-hdl.
- 2026-12-07 (A0, part 2): fw-proto-axi environment.
  - Separate ivpm env `env/proto/ivpm.yaml` (committed; force-added, `.gitignore` has `env/`):
    fw-proto-axi's dev deps with fw-hdl `branch: legacy` (b190e3e, dep-set default-dev, which
    brings dv-flow-libsynth, zuspec-*, xlsynth). `ivpm update -d dev` ok (`logs/a0-proto-ivpm.log`).
    `env/proto/.envrc` (copy of the top one, ignored) + `direnv allow`; run as
    `cd packages/fw-proto-axi && direnv exec ../../env/proto dfm run -j 1 <suite>`.
  - fw-proto-axi also reads `packages/fw-proto-axi/packages/{fw-hdl,verilog-axi,wb2axip}`
    by relative path: symlinks there (plus svunit) → `env/proto/packages/<p>`; hand-written
    `packages/fw-proto-axi/packages/dv-flow-package-map.yaml` points at env/proto (all
    git-ignored inside fw-proto-axi). The `packages/fw-hdl-legacy` worktree was removed.
  - `-j 1` needed: default parallelism OOM-kills cc1plus on the verilator PCH, and the killed
    builds leave invalid PCH files (fixed by one `--clean` run).
  - **`dfm run tests`: 14/14 pass** (`logs/a0-fw-proto-axi-tests.log`, ~19 min at -j 1 from clean).
  - `ip` takes longer than one 10-min command: running detached via
    `setsid nohup env/proto/run-baselines.sh ip fv-prove` (writes `.log` and `.rc` per suite).
- 2026-12-08 (A0, done): fw-proto-axi baselines.
  - Detached runs do NOT survive the end of a runner step (the `ip` run died mid-synth at the
    step boundary, no `.rc`). Instead rerun in the foreground with `timeout 580`: dfm caches
    finished tasks, so a rerun picks up where the last one stopped.
  - `env/proto/.envrc` had become blocked by direnv; `direnv allow env/proto` fixed it.
  - **`dfm run ip`: pass** (results.json counts total 1 / pass 1, no failures; 26 tasks;
    `logs/a0-fw-proto-axi-ip.log` is the finishing rerun, `-ip-part1.log` the first part).
  - **`dfm run fv-prove`: pass** (1/1; sby `axi4_slice_fv` prove `abc pdr` PASS and cover PASS,
    under 1 s; `logs/a0-fw-proto-axi-fv-prove.log`).
  - Failset for all fw-proto-axi baselines: empty.
- 2026-12-08 (A1, done): `fw-hdl-analyze dataset run analysis/dataset/ips/verilog-axi/ip.yaml`
  (from packages/fw-hdl, under `direnv exec .` in ROOT), default and `--variant composed-guards`:
  ~3 s each, all 30 records rewritten, `git diff` empty. Reference checkout at 516bd5d.
  `source.package: verilog-axi` added to the ip.yaml (fw-hdl commit), so `--src` is no longer
  needed here. Logs `logs/a1-dataset-{baseline,composed-guards}.log`.
  - direnv approvals (`.envrc`, `env/proto/.envrc`) were found revoked at the start of the step;
    run `direnv allow . env/proto` first each step.
- 2026-12-08 (K1, waiting for owner): `docs/kit-data.md` written: inventory for AXI4, AXI4-Lite,
  AXI4-Stream, rv; new annotations `fw_pin_fmt`, `fw_fact`/`fw_channels`/`fw_spec`/`fw_binds`/
  `fw_fact_kind` (defined on checker statements), `fw_facts` (rule classes); 10 AXI4 facts + 4 rv
  family facts; Q2 proposal (kit fact `by: protocol:<kit>#<id>` + `kit_rev`, `_check_by` stays
  designer-only, new `kit_fact()` in K4, no new label value).
  - Draft `schemas/kit.schema.json` + `tests/fixtures/interfaces/axi4.kit.json` in fw-hdl
    (0679758); analysis tests 205 pass, 1 skip (`logs/k1-analysis-tests.log`).
  - pyslang check (`logs/k1-pyslang.py`/`.log`): fw-hdl legacy + fw_proto + AXI4 core parse in
    0.02 s, 0 errors with the fw-hdl `src/*_if.sv` files added; syntax walk finds all attributes.
    Recommendation: keep descriptor files, generate them with a pyslang walk instead of an SV weaver.
  - Found: `axi4_rule_w_lanes` cites A3.4.3, the checker A3.4.4 for the same rule (fix in K3).
- 2026-12-08 (K2, done): fw-hdl 4410156. `kits/rv.kit.json` (hand-written, no `source`: derive
  from fw-hdl std `fw_rv_*` later), `kits.load_kit`/`match_ports` (prefix = name minus
  `valid`/`ready`; payload = longest prefix; partial: valid w/o ready, ready w/o valid, same
  direction), `rank.boundaries.kit_boundaries` (id `.:<prefix>`, producer = consumer = top,
  `kind: channel`, `kit: {kit, channel, role, dir, facts[by: protocol:rv]}`, evidence
  `{kind: kit}`, label from structure = `unknown`). Kit facts are in report.json only, not in
  contract.yaml (Q2 not signed off). `pin_interface` skips kit ports; `score._label` ignores
  port channels (first run without it dropped flat-top recurrence scores 0.18 -> 0.144).
  - Dataset diff (both variants, `logs/k2-diff.py`): each top gains its port channels as
    `unknown` boundaries (axi_cdma 0 -> 6, axi_ram 0 -> 5, AXI4 tops +10/+5); the 49
    `pin_interface` matches on verilog-axi (all seed-triaged fp) are gone; no other match, score
    or rank changes. Summary: `pin_interface` precision 20% -> 100%; triage rule
    `pin_interface:.*axi*` now matches nothing (D1 to drop). wb_dma ranking/acceptance unchanged.
  - Not met as written: axi_dma's 2 `*_desc_status_*` channels have `valid` but no `ready` in
    the RTL; reported as partial ("valid without ready"), not typed. A valid-only rv variant
    (sink always ready) is an owner question, asked with the K1 sign-off.
  - Partial matches come from `match_ports` but are not yet written to report.json (needs a
    report.schema change; do in K4 with the AXI4 kit).

### D1 (done)

- `triage.yaml` labels every match on axi_register, axil_register, axi_dma, axil_reg_if,
  axi_fifo (both variants). Rule: a recurrence is tp only when the register's own next value is
  arithmetic on itself (grep `x_next = x_reg +/-`); others fp (block-granular attribution).
  axi_dma: 16 of 82 recurrences tp (addr, op/input/output counters, 6 FIFO pointers,
  active_count, length), matching the doc's "about 15". Slice ready-reg recurrences: noise.
  axil_reg_if wide_mux: fp (2-way hold mux). composed-guards adds an fp
  `mmio_regfile:...axi_dma_rd_inst.addr_reg`. `pin_interface:.*axi*` rule dropped (K2).
- Misses noted: axil_reg_if has no mmio_regfile match, which is right (a bus-to-reg_* bridge,
  no registers inside). The `fifo` pattern misses axi_fifo's own FIFO (`mem[]` + rd/wr_ptr in
  axi_fifo_wr/rd); axi_ram and axi_vfifo_raw get no fifo/ram match either; axi_adapter has no
  matches (does not elaborate, owner follow-up 5).
- Summary: recurrence precision 22% labelled (26 tp / 8 noise / 82 fp). Tests 210 pass, 1 skip.

### D2a (done)

- All 20 tops of §4 D2.1 added to `ip.yaml` and surveyed in both variants: no survey failures
  (fw-hdl 218ec73; log `logs/d2-survey.log`). New records are unlabelled.
- Notes: `axi_axil_adapter` and `axil_adapter` elaborate (43/25 regs) but match nothing.
  verilog-axi's own `arbiter` (default PORTS=4, ARB_TYPE_ROUND_ROBIN=0: priority) gets no
  `arbiter` match, only width_conv x2 + replicated_logic; `priority_encoder` gets width_conv.
  `axi_fifo_rd`/`_wr` get only recurrences (fifo pattern misses them, as in D1).
- D2b blocker found: ip.yaml supports per-top `params` (-G), but records are written to
  `<top>@<variant>.json` (`dataset.run`, near `p = ds / "ips" ...`), so two entries of one top
  overwrite each other. Needs an optional per-entry `name:` (record file + record `top` key
  for the summary) - a small tested tool change.

### D2b (done)

- fw-hdl 222b26a: ip.yaml `tops` entries take optional `name:` (default the top). Record file
  `<name>@<variant>.json`; record gets a `name` field only when set (existing records
  byte-identical); summary rows/variant sections keyed by name; `--top` and triage `tops:`
  accept the module or the name; duplicate names rejected. Test `test_named_entries`.
- Entries `axi_register_t{0,1,2}`, `axil_register_t{0,1,2}` (all five `*_REG_TYPE` = t),
  `axi_dma_nolast` (AXIS_LAST_ENABLE=0), `axi_dma_unaligned` (ENABLE_UNALIGNED=1), both variants.
- Results (baseline): t0: 0 regs, 0 handshakes, no matches (bypass) - as expected.
  t1: only handshake_register (axi 25, axil 9) + recurrence (5, 5). t2: only skid_buffer
  (axi 25, axil 9). Checked by `test_repo_register_slices`. All matches labelled by existing
  triage globs.
- axi_dma_nolast: handshakes 1 -> 4 (tlast gone, more valid/ready groups recognised), match
  counts unchanged. axi_dma_unaligned: identical counts and register total (112) to default -
  the unaligned path adds combinational shift logic, no new register shapes (guess; not
  inspected).

### D3 (done)

- fw-hdl 0007730. `ref_reports.sh` takes optional `GPARAMS` (extra `read_slang` options).
  Reports gzipped under `dataset/ips/verilog-axi/reports/<entry>/`, provenance in
  `reports/PROVENANCE.md`; records re-surveyed (labelling unchanged). Run logs `logs/d3/`
  (driver `logs/d3/run.sh <name> <top> [gparams]`).
- RAMs at default ADDR_WIDTH=16 fail (slang unroll limit 4000 on the init loop; 16K words as
  flops is impractical anyway): new entries `axi_ram_a8`, `axil_ram_a8` (ADDR_WIDTH=8).
- `axi_crossbar` elaborates with `--ignore-initial` (closes the D3 investigation for it).
  `axi_adapter`: "unsynthesizable feature", also with `--ignore-initial` and M_DATA_WIDTH=64;
  left for fw-hdl-analysis (owner follow-up 5). `axi_dp_ram`: two clocks; yosys leaves the
  memory as a behavioural array that OpenSTA cannot parse; not pursued.

| Top (entry) | Flops | Area um2 | WNS ps (10 ns) | Worst paths start at |
|---|---|---|---|---|
| axi_dma (A1) | 4329 | 166835 | -37560 | (see §9 A1) |
| axi_cdma | 1843 | 71718 | -25387 | `out_fifo_rd_ptr_reg` (output FIFO read pointer, unbuffered fanout) |
| axi_fifo | 2768 | 103259 | -9144 | `axi_fifo_rd_inst.rd_addr_reg` (FIFO RAM read address) |
| axi_ram_a8 | 2162 | 83305 | -14164 | `read_addr_reg` (RAM read address -> 64-word mux) |
| axil_ram_a8 | 2084 | 80022 | 0 | input `s_axil_araddr` (min period 2.6 ns met) |
| axi_crossbar | 1940 | 98019 | 0 | `r_arb_inst.grant_encoded_reg` (read arbiter grant) |
| axi_register_t2 | 471 | 16936 | 0 | input `m_axi_arready` (skid ready path) |
| axil_register_t2 | 299 | 10804 | 0 | input `m_axil_wready` |
| axil_reg_if | 143 | 4765 | 0 | `reg_rd_ack` |

Large negative slack is unbuffered high fanout from a few pointer/address registers (no
resizing in the recipe), as on axi_dma.

### K1 sign-off (2026-12-08)
All five recommendations taken (§6 #4-7). valid_only: `kits/__init__.py::match_ports` makes a
valid without a ready a `KitChannel(ready=None)`, `variant` "valid_only"; kit boundaries carry
`kit.variant`, `handshake.ready` None. Dataset: 11 tops gain 1-2 port channels (record field
`boundaries.unknown` +1/+2): axi_dma* status groups, axi_cdma status, *_desc_mux status,
arbiter `grant_valid`, priority_encoder `output_valid`, axi_vfifo_enc (guess: its status valid).
fw-hdl 4c97509; 213 pass, 1 skip.

### K3 done (2026-12-08)
fw-proto-axi 0e681af: `kit` task in `src/flow.yaml` (pytask; `dfm run -j 1 kit` writes
`axi4.kit.json` in its rundir); `fw_proto/python/tests/test_kit.py` with golden
`golden/axi4.kit.json` (`--rev GOLDEN`; FW_PROTO_REGEN=1 refreshes); 34 python tests pass.
fw-hdl f4739f2: `analysis/tests/fixtures/interfaces/axi4.kit.json` replaced by the generated one
(source.rev 0e681af); `test_kits`/`test_schemas` validate it against kit.schema.json; 213 pass, 1 skip.
Baselines (env/proto): `fv-prove` pass, `tests` 14/14, `ip` 62 tasks no failure
(logs/k3-*.log). `ip` shows 6 warning tasks vs 3 at A0: the 3 `*-gen-img` builds were cached in
the A0 run; their warnings are Verilator WIDTHEXPAND in generated code, not from the annotations.
Not annotated: the rv_hold rule class (its facts come from the rv kit via `inherits`).

### K4 part 1 (2026-12-08)
fw-hdl 0d2096f. `kits/axi4.kit.json` shipped (copy of the generated fixture; a test checks they are
equal; no IVPM lookup). `kits.match_bus(ports, kit)`: rv channels (base kit `inherits[0]`) with
prefix `<bus><ch>` group into a `KitBus`; role from the fwd valid direction (`mgr` drives it), rev
channels must be opposite; required fields must be present, absent optional ones are listed
(`aw.qos`). A bus needs a whole write group (aw w b) or read group (ar r), so half buses
(axi_dma_rd, axi_fifo_wr, ...) count. `kit_boundaries` matches axi4 before rv: ids `.:<bus>.<ch>`,
`kit.bus`, facts = rv facts + axi4 facts naming the channel (cross-channel ones list `channels`,
the group on the bus); fact `by` is now `protocol:<kit>#<id>` (Q2 form) for rv too. Report only.
Dataset re-run (both variants): records and summary byte-identical, because records count
boundaries by label and each AXI4 channel replaces the rv channel K2 found on the same pins.
Per-top buses (`logs/k4-buses.py` -> `logs/k4-buses.log`): every axi_* top with an AXI port gets
its buses (crossbar/interconnect/adapter/fifo/register: s_axi sub + m_axi mgr; dma/cdma/vfifo:
m_axi mgr; axi_dp_ram: s_axi_a + s_axi_b); axil_* stay rv channels (K5). The crossbar's packed
multi-port `s_axi_*` is one bus. 218 pass, 1 skip.

### K4 part 2 (2026-12-08)
fw-hdl 7463d79. Contract schema `$defs/fact` is `oneOf` [designer fact, kit fact `{stmt, by:
protocol:<kit>#<id>, kit_rev, assertion?}`]; evidence kind `kit` allowed. `build_contracts` puts
every kit port channel in the top module's contract (pre-confirmed: the match is the
confirmation), id `<bus>.<ch>-><top>` for inputs, `<top>-><bus>.<ch>` for outputs, with its kit
facts from `candidates.kit_fact_entry` (`kit_rev` = kit `source.rev`, or `v<version>` for the
hand-written rv kit; `assertion` = the fact's checker carrier ref). The top gets no candidate
annotation. `confirm.kit_fact(contract, id, kit, fact_id, kit_rev=None)` adds one by hand (id
checked against the kit); `confirm_negative` refuses a boundary with kit facts; `_check_by` and
the confirm CLI stay designer-only. Step 5 (cross-channel group): a cross-channel fact is written
on each channel boundary of its group; the group itself is in the report (`kit.bus`,
`kit.facts[].channels`), not repeated in the contract. Check written: axi_register's 5 slice
stages (handshake_register/skid_buffer keyed on s_axi_awvalid, s_axi_wvalid, m_axi_bvalid,
s_axi_arvalid, m_axi_rvalid) map one-to-one to aw w b ar r. Dataset re-run (both variants):
byte-identical (the dataset does not write contracts). 223 pass, 1 skip. Not fixed: in
axi4.kit.json `b_match` and `b_after_write` share one stmt, because both annotate one assertion
under one comment (axi4_checker.sv near `b_ok`); the generator has no per-fact stmt.

### K5a (2026-12-08)

fw-proto-axi 46f37a4. Kit name **`axi4l`** (K1 had left `axil4`/`axi4l` open; `axi4l` matches the
`axi4` file prefix). Files: `src/core/fw_proto_axi4l_{defs,core}_pkg.sv`, `axi4l_{types,bundle}.svh`,
`src/checker/axi4l_checker.sv`; dfm filesets `axi4l-defs`, `axi4l-core`, `axi4l-checker` (not woven:
scope is analysis use). `dfm run kit` now writes `axi4.kit.json` and `axi4l.kit.json` (axi4 unchanged);
`test_kit.py` parametrized per kit (36 tests pass).
- Params: `ADDR_W`, `DATA_W` only (Lite has no user signals). Fields aw/ar `addr prot`, w `data strb`,
  b `resp`, r `data resp`.
- Facts (checker only, no rules package): `b_after_write` (aw,w,b, A3.3.1), `r_after_read` (ar,r, A3.3.1;
  not `r_match`: no ID), `no_exokay` (b,r, B1.1.1). Dropped vs kit-data §2.2: `w_lanes` (strobes are the
  full bus width in Lite; nothing to check beyond the pin width) and `one_beat` (structural: no
  `last` field; no checker statement to carry it).
- Checks run: verilator lint of checker and of core pkg (with fw_hdl_pkg, fw_proto_pkg), sv2v -DFORMAL,
  schema validation in fw-hdl, sim with planted faults (`logs/k5a-axi4l-tb.sv`: good 0/0, faults s=2),
  `dfm run kit`, `dfm run woven` still passes.

### K5b (2026-12-08)

fw-proto-axi 39cf06e. Kit **`axi4s`**, roles `transmitter,receiver` (the AXI4-Stream spec terms,
IHI0051A; not mgr/sub). Files: `src/core/fw_proto_axi4s_{defs,core}_pkg.sv`, `axi4s_{types,bundle}.svh`,
`src/checker/axi4s_checker.sv`; filesets `axi4s-{defs,core,checker}` (not woven); kit task and
`test_kit.py` list it (36 pass).
- Params: `DATA_W ID_W DEST_W USER_W` (0 = absent) and `HAS_KEEP HAS_STRB HAS_LAST HAS_READY`.
  One `fwd` rv channel `t`, fields `data strb keep last id dest user`, all `fw_opt`. TREADY is not a field:
  its absence is the fact `ready_optional`.
- Bundle typedef is `ty`, not `t` (the channel is `t`). Generator gotcha: a trailing `//` comment on the
  line before a `fw_fwd` member becomes that member's leading trivia and breaks its regex; put comments
  on their own line above.
- Facts: `keep_strb` (transmitter, IHI0051A 2.4.3: `(tstrb & ~tkeep) == 0` when both present),
  `ready_optional` (receiver, permission, 3.1.5: with HAS_READY=0 the tied-off tready must be 1).
  Dropped `packet_last`: no checkable statement (a consumer may ignore TLAST). Reset rule cites
  A3.1.2 (stream reset section number not checked).
- Checks run: verilator lint (checker; core pkg with fw_hdl_pkg/fw_proto_pkg), sv2v -DFORMAL, fw-hdl
  schema validation, sim with planted faults (`logs/k5b-axi4s-tb.sv`: reset, keep_strb, hold, no-TREADY
  all counted as expected), `dfm run kit` (3 kits), `dfm run woven` passes.

### K5c (2026-12-08)

fw-hdl 0160cf5. Ships `kits/axi4l.kit.json`, `kits/axi4s.kit.json` (golden copies, rev 39cf06e; also in
`tests/fixtures/interfaces/`). `kit_boundaries` default kits `("axi4", "axi4l", "axi4s", "rv")`: the fuller
kit first, so an AXI4 bus (which has every AXI4-Lite field) stays axi4. `match_bus` changes:
- bus prefix must end in `_` ('outvalid' is not axi4s bus 'ou');
- a kit channel with no required field (axi4s `t`) takes a channel only if every payload pin is a kit
  field. Not applied to other kits: axi_vfifo's reset `m_axi_rst` lands in the `m_axi_r` payload, and the
  general rule lost that read group;
- `_groups` skips facts over both `b` and `r` (axi4l `no_exokay`), as over `aw` and `ar` before.
Result (`logs/k5c-survey.log`, before: `k5c-survey-before.log`, script `logs/k5c-survey.py`): all 10 axil_*
tops are axi4l only; axi_axil_adapter 5 axi4 + 5 axi4l; axi4s channels on axi_dma (2), dma_rd/wr, vfifo
(2), vfifo_enc/dec; axi_dma = 11 typed channels (5 axi4, 2 axi4s, 4 rv). Per top, axi4 count and total
channel count unchanged on all 35 tops. Dataset records unchanged (they count boundaries, and each channel
is still one boundary). Tests 226 pass, 1 skip (`test_kits.py` 15).

### K6a part 1 (2026-12-08)

- fw-hdl 0a34b0c. `kits.match_kits(ports)`: every kit channel at any module's ports (same
  kit order and taken-pin rule as before); `kit_boundaries` now calls it (no output change).
- `handshake_register.fold`: stages of one instance sharing (v_in r_in v_out r_out) fold into
  one match when both valids are kit channel valids at the instance's ports and every d_in/d_out
  is that channel's payload. Folded params add `fields`, `kit_in`, `kit_out` (e.g.
  `axi4:s_axi.aw`), `width` is summed; signals/evidence list every field. Unfolded stages are
  byte-identical to before. `skid_buffer` folds the same way. `stages()` itself is unchanged
  (cross_boundary_waste and findings still see per-field stages).
- Test `test_axi_register_stages_fold_per_channel`: axi_register 25 stage matches -> 5 (AW: 9 fields -> 1).
- Dataset re-run, all IPs both variants: wb_dma, wb_conmax unchanged (acceptance ranking unchanged);
  16 verilog-axi records change, only by folding (`logs/k6a-diff.log`): axi_register 20+5 -> 3+2,
  _t1 25 -> 5, _t2 skid 25 -> 5; axil_register(_t1) 9 -> 5, _t2 skid 9 -> 5; axi_crossbar
  80+20 -> 12+8; axil_crossbar 20+16 -> 12+8. `slack_histogram` findings (one per positive
  candidate on a critical path) fold with them: axi_register_t2 9 -> 1, axil_register_t2 2 -> 1.
  Rerun is byte-identical. Tests 227 pass, 1 skip.

### K6a part 2 (2026-12-08)

- `fifo.match` now groups memories of one instance with the same (`wptr`, `rptr`) pair; the
  group folds into one match when every memory meets one kit channel's payload at the
  instance's ports (read data reach an output payload pin directly or through one register, or
  an input payload pin is written in directly or through one register; a channel the FIFO
  drives is preferred). Folded params keep `memory` (first memory, so `rank/findings.py`
  occupancy lookups still work; all memories share the pointers) and add `memories`, `fields`,
  `kit`; `width` is summed. Unfolded FIFOs are unchanged.
- Test `test_axi_dma_fifos_fold_per_channel`: axi_dma rd output FIFO 6 -> 1
  (`axi4s:m_axis_read_data.t`), wr output FIFO 3 -> 1 (`axi4:m_axi.w`). Tests 228 pass, 1 skip.
- Dataset re-run, all IPs both variants (`logs/k6a2-diff.log`): wb_dma, wb_conmax unchanged;
  fifo counts fold in axi_cdma 3->1, axi_dma(_nolast,_unaligned) 9->2, axi_dma_rd 6->1,
  axi_dma_wr 3->1, axi_vfifo 11->2, axi_vfifo_dec 16->3, axil_crossbar 16->8. slack_histogram
  folds with them (axi_cdma 56->54, axi_dma 96->89).
- Loose label (known): axil_crossbar's per-slave transaction FIFOs (`fifo_decerr`+`fifo_select`)
  fold under `axi4l:m_axil.r`/`.b`, and axi_vfifo_dec's `ctrl_fifo_seg` (5 memories) under
  `rv:input`: these are routing/control FIFOs whose contents steer, not carry, the channel's
  payload. The fold is right (shared pointers); the `kit` label only says which channel the
  contents reach. Probe: `logs/k6a2-fifo-probe.py <top> <files>` (from packages/fw-hdl).

### K6b (2026-12-08)

- Mechanism (structural, kit-labelled): `fixed_delay.chains()` marks a chain `cdc` when its
  head is a register clocked from another clock than the stages (both clock nodes traced to
  comb leaves, so a port-connected clock counts as one). `fixed_delay` skips `cdc` chains (a
  synchronizer, like a chain headed by a top input). New positive pattern `cdc_channel`
  (`patterns/cdc_channel.py`): one match per instance that has `cdc` chains and kit channels
  at its ports; params `channels` (kit labels), `synchronizers` [{head, stages}], `N`;
  confidence 0.7. A cross-clock chain in an instance without kit channels is reported by
  neither (unlabelled; not a fixed delay either).
- Tests `test_axil_cdc_is_cdc_channel_not_fixed_delay` (axil_cdc_rd: channels s/m ar,r; heads
  m_flag_reg, s_flag_reg; N 2) and `test_cross_clock_chain_is_no_fixed_delay` (inline
  2-clock module: same-clock copy chain stays fixed_delay). Tests 230 pass, 1 skip.
- Dataset re-run, all IPs both variants (`logs/k6b-dataset.log`): only axil_cdc changes,
  4 `fixed_delay` negatives -> 2 `cdc_channel` positives (rd_inst, wr_inst). wb_dma ranking
  unchanged. fw-hdl b25016a.
- Triage row `fixed_delay:axil_cdc.*_flag_reg` (fp) now matches nothing: update in K6d.

### K6c (2026-12-08)

- Mechanism: `mmio_regfile` removes from its address-port candidates every payload pin of a
  spec-bus kit channel (axi4, axi4l, axi4s; `match_kits` info has `bus`) whose field is not
  `addr` (`_not_addr_pins`). Generic `rv` payloads carry no field names and stay candidates
  (so wb_dma/wb_conmax are untouched). An instance whose best decode was such a field either
  loses the match or falls back to its next-best decode.
- Tests: `test_mmio_regfile_needs_kit_address_field` (inline AXI-Lite manager decoding
  `rresp`: no match, match again with the rule patched out; subordinate decoding `awaddr`:
  still 4 regs), `test_axi_dma_rresp_decode_is_no_regfile` (axi_dma_rd, axi_cdma).
- K6b bug found: `cdc_channel` took a stage's owner as `rpartition(".")`, so a synchronizer in
  a generate block (`axi_vfifo.axi_ch[0]...`) raised KeyError. `dataset run` aborted at
  axi_vfifo, so K6b's re-run never refreshed axi_vfifo and the tops after it. Fixed (longest
  instance-path prefix); test `test_axi_vfifo_generate_block_synchronizers`.
- Dataset re-run, all IPs both variants (`logs/k6c-dataset.log`, diff `logs/k6c-diff.log`):
  wb_dma, wb_conmax unchanged (acceptance ranking unchanged). mmio_regfile changes:
  - gone: axi_dma_rd (both; rresp), axi_cdma baseline (rresp), axi_ram/axi_ram_a8 baseline,
    axil_ram, axil_ram_a8, axil_dp_ram (both; `mem` "decoded" by `wstrb`);
  - axi_dma, _nolast, _unaligned: 2 -> 1 (rd_inst out_fifo_tdata/addr_reg gone;
    wr_inst active_count_av_reg stays, a decode of the rv descriptor `tag`);
  - re-anchored, same key: axi_cdma composed-guards (rresp/rdata -> rv
    `s_axis_desc_write_addr`/`tag`, 33 -> 24 regs, no read mux), axi_ram composed-guards
    (arsize -> araddr, read mux lost, score 0.018 -> 0.014).
  - axi_vfifo (K6b fix): `fixed_delay` 5 -> 3, `cdc_channel` +1 (heads cfg_enable_reg,
    sts_sync_flag_reg; channels m_axi.*, m_axis.t, s_axis.t).
  Tests 233 pass, 1 skip. fw-hdl 155d28a.
- For K6d: triage rows `mmio_regfile:axi_dma.axi_dma_rd_inst.out_fifo_tdata` and
  `...axi_dma_rd_inst.addr_reg` now match nothing; `...axi_dma_wr_inst.active_count_av_reg`
  stays fp; axi_vfifo `fixed_delay` rows may need review.

### K6d (2026-12-08)

- `triage.yaml` (verilog-axi) follows the kits; `dataset summary` "Stale verdicts": None
  (was 3). fw-hdl 52350f4.
  - retired (comment kept): `fixed_delay:axil_cdc.*_flag_reg` fp (K6b),
    `mmio_regfile:axi_dma.axi_dma_rd_inst.out_fifo_tdata` fp and `...addr_reg` fp (K6c).
  - new: `cdc_channel:axil_cdc.*_flag_reg` tp (kit-labelled CDC channel);
    `cdc_channel:axi_vfifo.cfg_enable_reg` noise (2-flop sync of a config bit, not a channel);
    `fixed_delay:axi_vfifo*rst_sync_1_reg` noise (reset synchronizer, 6 matches incl.
    axi_vfifo_raw); `mmio_regfile:axi_ram.read_addr_reg` fp (composed-guards, burst address).
  - widened: `fifo:axi_*dma*out_fifo_*` tp (now also axi_dma_rd/wr, axi_cdma; note: one per
    channel since K6a); `mmio_regfile:axi_*dma*active_count_av_reg` fp (axi_dma_wr, axi_cdma).
  - handshake_register note: one match per channel (K6a), verdicts unchanged.
- Pattern totals: fixed_delay 6 untriaged -> 6 noise; cdc_channel 2 tp/1 noise; fifo 6 -> 9 tp;
  mmio_regfile fp 3 -> 4.
- Still untriaged (not changed by K6; left for later triage): axil_crossbar `fifo_decerr`,
  axi_vfifo(_dec) `out_fifo_tdata`/`seg_mem_end` (fifo, mmio_regfile), axi_crossbar
  `thread_count_reg`, axi_{c,}dma_desc_mux, axi_interconnect `m_axi_wdata_reg` (mmio_regfile).
- K6 Exit check: fixtures per change (test_kits.py `-k fold`, `-k fifos_fold`,
  `-k "cdc or cross_clock"`, `-k "regfile or vfifo"`); wb_dma and wb_conmax records
  byte-identical to pre-K6 (fw-hdl 0160cf5), so the acceptance ranking is unchanged; dataset
  re-run and explained in §9 K6a-K6c. Tests 233 pass, 1 skip (`logs/k6d-tests.log`). K6 done.

### K7a (survey, no code change)
- K7 split: K7a survey, K7b checkers on the `ip` benches, K7c new IPs, K7d formal.
- `ip` benches: DUT pins are wires of the emitted top, `u_sim.dut_core_<port>_<field>`
  (axi_ram port `s`; crossbar `s0,s1,m0,m1`). Today's protocol checks there are class-level
  (`ip_axi_rules` on abstractor paths). K7b binds the pin checker by hierarchical connection in
  `<ip>_tb.sv` with COUNT_ONLY and adds its counts to the bench's errors.
- No AXI4-Lite transactor/abstractor exists in fw-proto-axi (K5a shipped core, checker and kit
  only), so `axil_ram` cannot be a class-API wrapped IP as `docs/reference-ips.md` describes.
  K7c gives it a plain SV bench (random Lite manager, reference memory, `axi4l_checker`);
  a Lite transactor is out of scope. `axi_register` is wrapped like `axi_crossbar`.
- Formal: `tests/formal/run_sby.sh` has a fixed file list; K7d adds its own script and
  harnesses (`axi_register_fv.sv`, `axil_register_fv.sv`; s side ASSUME_MGR, m side ASSUME_SUB),
  REG_TYPE via chparam, BMC + abc pdr, teeth as sed mutants of a copy of the verilog-axi RTL.
  Detail: packet note `state/notes/k7a.md`.

### K7b (checkers on the `ip` benches)
- fw-proto-axi 142dc83: `IP_AXI_PIN_CHK` (`tests/ip/common/ip_axi_pin_chk.svh`) puts
  `axi4_checker` (COUNT_ONLY, both sides asserted, MAX_OUT 32) on the emitted top's DUT wires;
  `axi_ram_tb.sv` (port s) and `axi_crossbar_tb.sv` (s0, s1, m0, m1) add the counts to errors.
- `dfm run -j 1 ip.axi-ram` / `ip.axi-crossbar`: PASS, every checker 0/0 failures
  (`logs/k7b-ram.log`, `logs/k7b-xbar.log`). So the kit's spec-confirmed facts hold on axi_ram
  and axi_crossbar under these benches' traffic.
- Teeth: the built image rerun with `+plant_chk` (RLAST hidden from the checker) fails:
  axi_ram 1465 mgr / 1482 sub failures; crossbar s0 2514/13, s1 7285/187, m0 30/75, m1 68/216
  (`logs/k7b-{ram,xbar}-plant.log`). Run: `rundir/fw.proto.axi.ip.<ip>-img/obj_dir/simv +plant_chk`.
- Not re-run: `ip.demofull`, `ip.presets` (no file they use changed). docs/reference-ips.md
  "Adding an IP" step 6 describes the checker bind.

### K7c (new IPs under checkers)
- K7c1, fw-proto-axi 64d4dad: `tests/ip/axi_register`: one image, `reg_sys` with three
  `axi_register` instances side by side, every `*_REG_TYPE` = 0, 1, 2 (per-instance `reg_type`
  in `reg_rtl::extern_map`); netlist ref `tests/ip/axi_register/reg_sys_ref.sv` generated from
  the field list, matches; synth ok. `ip.axi-register` in the `ip` root.
  `dfm run -j 1 ip.axi-register`: PASS, 423 data checks, 0 checker failures. `+plant` 3 errors;
  `+plant_chk` fails on all 6 ports (logs/k7c-*.log).
- K7c2, fw-proto-axi 70502dd: `tests/ip/axil_ram/axil_ram_tb.sv` (plain SV, random Lite manager,
  reference memory, PIPELINE_OUTPUT 0 and 1, `axi4l_checker` COUNT_ONLY); `ip.axil-ram` in the `ip`
  root. Debug checker printing the failing line: `logs/k7c-axi4l_checker_dbg.sv`.
- **Finding: axil_ram breaks A3.3.1.** Its write FSM sets awready, wready and bvalid from the same
  `*_next` (axil_ram.v, write `always @*`), so BVALID rises in the cycle AW/W are accepted; at
  PIPELINE_OUTPUT=0 RVALID rises with ARREADY the same way. The response is up before the handshake
  it answers completes. Data is still correct. The checker's b_after_write / r_after_read flag it once
  per such cycle. The bench counts those cycles itself (`n_early`: awvalid&&awready, or PIPE 0
  arvalid&&arready) and requires sub-side failures == n_early, mgr-side == 0.
  PASS 1856 data checks; PIPE0 0/833 (833 early), PIPE1 0/464 (464 early) (logs/k7c-axil-ram.log).
  Teeth on the dfm image: +plant 20 errors, +plant_chk 1845 (logs/k7c-axil-ram-plant.log).
  Open for the owner: the kit's b_after_write / r_after_read facts are false for axil_ram, which
  matters if the analysis (D4) trusts them on this top.

### K7d (formal: register slices against the checkers)
- fw-proto-axi fb2e4b8: `tests/formal/fv_reg.sh <axi|axil> <bmc|prove|cover> <depth> <work> [rtl]`,
  harnesses `tests/formal/axi_register_fv.sv`, `axil_register_fv.sv` (DUT from
  `packages/verilog-axi/rtl`, ADDR 16, DATA 32, ID 1; free manager on s, free subordinate on m;
  s checker ASSUME_MGR, m checker ASSUME_SUB, so the register's side is asserted on both ports).
  `FV_REGTYPE` sets all five `*_REG_TYPE`. dfm: `formal.reg-bmc`, `formal.reg-prove` (root
  `fv-reg`, ~100 s), `formal.reg-teeth` (in `fv-teeth`).
- Results: BMC depth 12 PASS for both at type 0, 1, 2. abc pdr proves axil_register at 0/1/2 (~1 s
  each) and axi_register at 0; axi_register at 1/2 did not finish in 400 s (bounded only).
  Covers (type 2): a write B and a read RLAST reached through each register. Teeth: 5 RTL mutants
  (AR overrun in the simple buffer, skid drops an AR, RLAST dropped, Lite B valid out of reset,
  Lite R withdrawn after a stall) all FAIL.
- **Finding: sync reset vs A3.1.2.** With a reset after the first (`FV_DEFINES=-DFV_RERESET`),
  axi_register at types 1/2 keeps m_axi AWVALID/WVALID high in the first cycle of reset (its valid
  registers clear at the next edge); the checker's "VALID low during reset" rule fails. The harnesses
  therefore allow one reset only. The same holds for any verilog-axi top with registered VALIDs.
- Harness limits (not RTL faults): AXI4 writes full-width and aligned (the checker cannot check strobes
  of a W beat that runs ahead of its AW on s, but the register may put the AW first on m, where they
  are checked); m-side checker MAX_OUT 4 vs 2 on s (the AW register holds back up to two AWs, so more
  W bursts run ahead on m). No data-integrity scoreboard: payload is only checked by the protocol rules.
- axil_register does not answer early (unlike axil_ram): it only forwards, so b_after_write holds.

### D4 (done)
- Dataset re-run, all IPs both variants (`logs/d4-run.log`, 0 Traceback): byte-identical to the
  committed records (fw-hdl 52350f4). "Before" = records at fw-hdl a165d17 (last commit
  without kits, 15 tops). Compare: from packages/fw-hdl `python3 ../../logs/d4-compare.py
  [baseline|composed-guards]` (`logs/d4-compare-{baseline,cg}.log`).
- Measured: pin_interface 52 (11 tops) -> 0; axi_dma boundaries 4 -> 15 (11 kit), axi_cdma 0 -> 7;
  axi_dma fifo 9 -> 2; axi_register stages 20+5 -> 3+2, axi_crossbar 80+20 -> 12+8; axil_cdc
  4 fixed_delay -> 2 cdc_channel; axi_dma recurrence 82 and worst-slack tie 42 unchanged.
- Record `boundaries` counts kit channels under the structural label `unknown` (kit typing not
  in the record).
- `docs/kit-results.md` (fw-hdl 3096fd5): the table measured, what the kits did not fix, K7 findings.

### X1 (done)
- fw-hdl 757a34f: `docs/analysis/verilog-axi.md` "Kits as built" paragraph under the
  "What this would have changed here" table, linking `docs/kit-results.md`; dataset README
  "Protocol kits" (kit channels under `unknown`, per-channel folding, `cdc_channel`,
  wb_* unchanged). 5210511: README IP list (verilog-axi 45 records, 9 with timing).
- fw-proto-axi 46ab2dc: `docs/overview.md` "Kit descriptor" (attribute table, `kit` task,
  goldens, copy into fw-hdl) and Lite/Stream checkers; `docs/writing-a-protocol-package.md`
  "10. The kit descriptor" (axi4l example, 4 steps, generator command line).
- Hand-back (`logs/x1-commits.md`), nothing pushed:
  - ROOT `fw-verilog-axi-kits`: 31 commits on `main` (= origin/main 39e9662).
  - fw-hdl `fw-verilog-axi-kits`: 21 commits on `mballance/analysis` (= origin a165d17).
  - fw-proto-axi `fw-verilog-axi-kits`: 10 commits on `main` (= origin/main 5c609f4).
  - fw-proto-axi still builds against fw-hdl `legacy` (b190e3e, env/proto); the new fw-hdl
    library is not used by it.
- Pushed on owner's yes (2026-12-08) to origin `fw-verilog-axi-kits`: fw-hdl 5210511,
  fw-proto-axi 46ab2dc, ROOT (this commit). PR compare links: fw-hdl `main...fw-verilog-axi-kits`
  (base should be `mballance/analysis`), fw-proto-axi `main...fw-verilog-axi-kits`.
