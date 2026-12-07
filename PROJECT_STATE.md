# PROJECT_STATE — warehouse_app

Compressed 2026-11-06. Full prior history: `git show 810dacc:PROJECT_STATE.md`, TASKS.md (W1–W46),
W49 evidence: docs/proofs/2026-11-05-sr-counted-input-protection.md.

## W61 (2026-12-07) — Pick List print: warehouse layout, Desk-editable — merged to main, deploy pending
- Root cause: the app pinned its own `Format Print Pick List` in
  `Warehouse Fulfillment Profile.dry/frozen_print_format`; `/printview?...&format=<it>` bypassed the
  format chosen in Desk, so customizations never appeared.
- Fix: `ensure_pick_list_print_format()` seeds that layout once (create-only, never overwrites it),
  clears the profile pins, and makes it the DocType default only while none is chosen. Desk edits to
  the format show up immediately; a default chosen in Desk is never overwritten.
- Evidence: 7 unit tests; live HTTP suite 28/28 (edit-in-Desk, admin default kept, dirty-state
  migrate repair, idempotent x3); Chrome render 11/11 + SPA path 7/7; 2 extra `bench migrate`.
  Merged PR #7 (`065cc51`) on 2026-12-07; the W59 company/phone hardcode it reintroduced was
  removed again during the merge. Deploy pending (pull + one `bench migrate`).
- Known gaps: `api.py:273` still hardcodes `Format Print Packing Slip`; `PickingPanel.onPrint` is dead
  code; `print_paper_size`/`*_print_copies` are validated but never read by any print path.

## W60 (2026-12-04) — Remarks otomatis di Inventory Movements — implemented, not committed
- Movements/Stock Cards now derive remarks from the Work Order behind the Stock Entry:
  `<item> Produksi <d Month yyyy> (Adon <n>)`, e.g. `Dough Keju Produksi 1 Desember 2026 (Adon 2)`.
  One Stock Entry may carry several Work Orders/adonan, so adonan numbers are merged per item+date
  (`12-13, 15-16`) and the Movements aggregate row shows the newest date plus `(+N tanggal lain)`.
- Read-time derivation only (no new fields, no document writes); Works for both handover
  (MR Item `custom_work_order`) and warehouse Production page (`Stock Entry.work_order`).
  Derived label wins over the document's own remarks for those Stock Entries; export Movements
  gains a Remarks column. Proof: `docs/proofs/2026-12-04-inventory-remarks.md`.
- Evidence: 17 new unit tests (31 with inventory_company), live dev data for 1/4/6-WO entries,
  endpoint + CSV + browser verified on dev.localhost. `test_partial_picker` failure is pre-existing.

## W59 (2026-12-04) — Merge PR #4 + #5 (warehouse) & production-app #9 — merged locally, not pushed
- Merged `--no-ff` into `main`: PR #4 (Production page + BOM recipes in Settings), PR #5 (print-format
  seed), production_app PR #9 (Tanggal Produksi in the Tambah Plan wizard). Commits `4d26a76`,
  `5625791`, `6b988d9` (warehouse) and `51554f9` (production).
- Fixed after merge review: Packing Slip no longer overwritten on migrate; hardcoded company name/phone
  removed from both print templates; BOM materials now in stock UOM; `_handover_fields_available` used
  `table_exists` on a Single (always False -> Settings could never save); parallel saves of the same
  Single deadlocked. Proof: `docs/proofs/2026-12-04-production-merge.md`.
- Verified on dev.localhost (bind-mount overlay `docker/compose.dev.appmount.yaml`, no image rebuild):
  Production page, Settings save, wizard date, 2x migrate keeps print-format md5. Scratch-site gate 4/4
  and rewritten `test_production` 4/4 on srcount.localhost, residue 0.
- Open: push/merge on GitHub, image rebuild, prod stack. Pre-existing failures unchanged:
  `test_sr_client_script` node suite, `test_14_no_change_all_matched_behaviour`, `test_sr_install`
  mock (no `ignore_permissions`).

## W58 (2026-12-01) — Inventory Stock Balance export DONE (deployed to dev.localhost:8000)
- `inventory.export(kind="balance")`: same filters as the screen, period ignored, xlsx/csv, Total row, filename "Stock Balance". 100k row cap like the other tabs. `_stock_balance` helper extracted so screen and export share one query.
- SPA: Export button now visible on the Stock Balance tab (was hidden).
- Evidence: test_inventory_company 14/14 (new test_export_balance), inventory-regression 5/5, `npm run build` OK. HTTP on dev.localhost: real `Stock Balance.csv` (1962 data rows + header + Total, stock value 4,475,159,867.98) and valid xlsx.
- Dev deploy: warehouse_app added to compose.dev.yaml bind mounts (docker/ is local-only), app containers recreated; no image rebuild. w40_gate extended with `export_balance` (not run — no safe test site).

## W57 (2026-11-30) — Verified locally, not deployed
- The Desk posting-time balance refresh preserves counted qty and serials. On sites with POS Next, Desk drafts now use its existing row-retention behavior; standalone Warehouse App keeps the native server filter. Submit and ledger rules are unchanged.
- Six focused client tests, two controller unit tests, and three srcount integration tests passed. The broad client suite still has the pre-existing posting indicator translation mismatch. Browser verification and deployment are pending.

## CURRENT (2026-11-06) — W49 SR count protection: committed 810dacc (not pushed/deployed), NOT production-ready
- In progress (uncommitted): TDD fixes for review findings H1, H2, M4, M5 (scope: warehouse_app only; H3/POSNext out of scope).
  - H2: stock UOM/factor must come from Item master, never row.stock_uom payload.
  - H1: reject custom_qty_after not exactly storable at its field precision (no silent rounding, no global precision change).
  - M4: Undo leaves stale typed snapshot -> Save blocked (keep in-flight/no-blur protection).
  - M5: Qty/rate lock not reapplied after import fill_grid / custom->serial item change.
  - Status: ALL FOUR FIXED, committed after 810dacc (user-approved 2026-11-06; not pushed/deployed). See below.
- Open after this round: H3 POSNext incompatible (adapter needed; handoff HANDOFF_POS_NEXT_SR_COUNT_PROTECTION.md rev 3 vs d171a3b: 5 call sites incl. import, revise edge case 4b).
- dev.localhost (2026-11-06) already runs d171a3b code (image + custom field) WITHOUT the POSNext adapter: outlet custom-UOM Stock Opname saves fail there; tokenless docs RECO-OTPameran-261009001 (Draft) and RECO-TRNG-261105001 (Approval Pending).
- User decision 2026-11-06: POSNext re-confirms (confirm_count_rows) in submit_opname initial state after stamping posting; HQ approval never re-confirms.
- Blockers before deploy: POSNext adapter + paired release, cloud recheck (cloud Frappe 16.55.2 / ERPNext 16.53.0 vs srcount 16.52.0/16.51.1), SR Client/Server Script backup (migrate disables W23/W26), deploy approval.
- Rollback rehearsal DONE on srcount (cc0634b <-> 810dacc): clean, idempotent, no stock doc mutated; drafts made while rolled back need re-confirm after roll-forward. Not rehearsed: image deploy, browser asset cache, cloud.

## Fix round 2026-11-06 (H1/H2/M4/M5) — done, committed
- TDD RED->GREEN per finding (unit, node, and integration test_17/18 RED against 810dacc sr_uom.py). Evidence table in proof "Fix round H1/H2/M4/M5".
- Results: pytest 120 + 41 subtests; node 81/81; srcount integration 18/18 OK, residue 0; browser M4/M5 PASS (draft 00292 created+deleted).
- Final Opus review: H1/H2/M5 CLOSED; M4 PARTIAL (same-value retype) -> fixed + RED/GREEN + browser recheck; no further review round.
- Helper contract: signatures unchanged; stricter behaviour (master stock UOM, After precision) recorded in HANDOFF 3b.
- OPEN low: Desk Float control rounds typed After to field precision (srcount: 2) before the server check; row is rejected with an indirect message, nothing saved. H1 message reached via API/import.

## Runtime and fixtures (srcount)
- Stack erpnext-srcount: srcount.localhost:8003, DB :3310, image erpnext16:local; only warehouse_app bind-mounted (docker/compose.srcount.mount.yaml) -> git switch + migrate + restart = live code. POSNext 2.16.0 baked.
- Controller MRO: ExtendedCustomStockReconciliation -> warehouse_app StockReconciliationUOM -> pos_next CustomStockReconciliation -> ERPNext. doctype_js loads both apps' stock_reconciliation.js.
- Keep fixtures: company `_Test SR Count Co`, items W49E2E-PACK (Pcs, Pack=6)/-SER, MAT-STE-2026-00185, MAT-RECO-2026-00186/187/197/198, 00235-00244, 00254, 00264-00272, warehouse "W49 Repro - _SCC". Bin W49E2E-PACK @ Stores = 6336 @1000. DB backup 20261106_043819.
- DO NOT touch: 00268/00272 (submitted WITHOUT ledger = bench execute retry-without-rollback artifact, Frappe 16.52), drafts 00267/00269-00271 (hold POSNext open-opname guard on 4 _SCC warehouses).
- Test rule: never assert stock via `bench execute` on raising functions; use run-tests (rollback) or explicit try/rollback; new isolated fixtures only.

## Test commands
- Node: `SR_SCRIPT=warehouse_app/public/js/stock_reconciliation.js NATIVE_SR_SCRIPT=warehouse_app/tests/fixtures/native_stock_reconciliation.js node --test warehouse_app/tests/sr_client_script.test.mjs`
- Unit: `python3 -m pytest warehouse_app/tests/test_sr_client_script.py warehouse_app/tests/test_sr_uom.py warehouse_app/tests/test_sr_endpoints.py warehouse_app/tests/test_sr_import_uom.py warehouse_app/tests/test_sr_access.py warehouse_app/tests/test_sr_class.py warehouse_app/tests/test_sr_install.py warehouse_app/tests/test_inventory_company.py -q`
- Integration: `docker exec -w /home/frappe/frappe-bench/sites erpnext-srcount-backend-1 bash -lc 'bench --site srcount.localhost run-tests --lightmode --module warehouse_app.tests.test_sr_count_integration'`

## W49 history (condensed; details in proof)
- Rounds 1-6 (2026-11-05): implementation + 6 review/fix rounds; final round 6: node 72/72, pytest 112, integration 16/16, browser 1056 Pack -> 6336 Pcs Save/reload/Submit/reload + ledger (00238, 00241, 00244).
- Commit 810dacc (user-approved). Opus full review: 0 critical, 3 high (H1, H2, H3), 2 medium (M4, M5).
- Spec rev3.1: fingerprint posting ctx = "now" when set_posting_time=0, exact date+time when 1; toggle invalidates.
- Server adapter simulation: without adapter POSNext save rejected; with adapter OK, 1056/6336 unchanged.

## Earlier work (all DONE; details in TASKS.md / git history)
- W48/W47 (2026-10-12): SPA Requests dialog close fix, floatbar sizing; not pushed to frappe.cloud.
- W42-W46 (2026-10-10): Inventory/Requests responsive + filter changes. Incident: stack 1oktober2026 site went BLANK (volume empty) — not production data.
- W41 (2026-10-09): full SPA /gudang redesign (no Tailwind/frappe-ui; server-side pagination). W40: Inventory page (Stock Cards, Movements, export, recalculate).
- W39: grid edit-row dark-screen fix (idempotent column hide). W38/W37/W36: Box columns removed from report/SPA.
- W33-W35: SPA /gudang live; W34 retired classic Desk UI (only SPA entry). Rollback W34: `git revert 2032bc2` + migrate.
- W21-W32: Default Inventory UOM, SE rate per UOM (W21/W32), SR in inventory UOM (W23/W23b), Import Stock Count on SR form (W25/W26), Pick List + batch UOM (W31), native roles SM/SU (W24).
- W9-W20: handover request board, settings, group requests (W19), sidebar/logo/FC readiness.
- Parked: Item Custom DocPerm only "POSNext Cashier" (Stock User/Manager 403 on Item) — user decision; 403 Stock Settings modal for pure Stock User on SE.

## Operational lessons (keep)
- Changing hooks.py requires `bench clear-cache`. Restart web workers after Python changes (bench execute runs a fresh process and misleads).
- `bench execute` swallows/retries exceptions and commits — use run-tests or try/rollback for stock tests.
- Frappe saves 0.0 for never-filled custom Float: custom row marker = custom_uom set, not custom_qty_after.
- Cleanup must be scoped by exact fixture names (no LIKE '_T_%' wildcards).
- This file is tracked in git (pre-existing); kept, not untracked.
