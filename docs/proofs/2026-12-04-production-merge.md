# Bukti merge PR produksi gudang + print format + tanggal Production Plan

Tanggal: 2026-12-04. Sumber:
- `Muhayustrid/warehouse-app` PR #4 `feat/production-upstream` (halaman Production + resep BOM di Settings).
- `Muhayustrid/warehouse-app` PR #5 `fix/print-format-seed` (jangan timpa print format saat migrate).
- `Muhayustrid/production-app` PR #9 `feat/plan-wizard-cards` (Tanggal Produksi di wizard Tambah Plan).

Merge lokal `--no-ff` di `main` (belum push): warehouse_app `4d26a76` + `5625791` + build `6b988d9`;
production_app `51554f9`.

## Perbaikan setelah review merge

1. **Packing Slip ikut menimpa.** PR #5 hanya menghentikan seed Pick List; Packing Slip masih
   `save()` tiap `after_migrate`. Kini keduanya "create once, never overwrite" — test
   `test_print_format_seed` menguji dua fungsi.
2. **Identitas hardcoded di template cetak.** `"PT. JUARA ROTI INDONESIA"` dan `08114232789`
   dihapus dari kedua template; header jatuh ke Company dokumen atau Global Defaults, phone/email
   hanya tampil bila Company punya nilainya.
3. **UOM bahan salah basis.** `_bom_materials` memakai `BOM Item.qty` (UOM baris) padahal Work Order
   dan Bin memakai stock UOM. Sekarang `stock_qty`, dan `_display_uom` memprioritaskan W21
   `custom_default_inventory_unit_of_measure`.
4. **Save Settings selalu gagal.** `_handover_fields_available()` memakai `table_exists()` pada
   DocType Single (`Manufacturing Settings`), yang selalu False karena field-nya di `tabSingles`.
   Akibatnya Source/Target kosong dan tombol Simpan selalu menolak, termasuk daftar Resep produksi.
   Kini memeriksa `DocType` + meta field.
5. **Deadlock saat Simpan.** Tiga penyimpanan paralel menyentuh Single `Warehouse App Settings`
   yang sama; PATCH bertabrakan (`QueryDeadlockError`). Kini berurutan di `SettingsPage.vue`.

## Verifikasi

- Gate sementara di `srcount.localhost` (4 tes, lalu dihapus): context hanya 2 gudang, material
  dalam stock UOM (12 Pcs untuk 1 Pack), tolak kekurangan bahan tanpa membuat dokumen, satu klik
  = WO Completed + Stock Entry submitted + stok bergerak (28 Pcs sisa, output 6 Pcs), dan
  `upgrade.apply()` tidak mengubah md5 kedua print format. **4/4 OK**.
- `warehouse_app.tests.test_production` di `srcount.localhost`: **4/4 OK**, fixture sendiri
  (item/BOM/SE berprefiks `WAP-`), residu 0 termasuk `Warehouse App Production Recipe`.
- Migrate `dev.localhost` dua kali: `Format Print Pick List` md5 `6412b83b…`,
  `Format Print Packing Slip` md5 `19c2645a…` dan `modified` tidak berubah.
- Host pytest: `test_print_format_seed` 2/2; suite SR/inventory 126 passed + 41 subtests
  (`test_sr_client_script` gagal node-suite: pre-existing, sama pada `aa138d6`).
- Integrasi `test_sr_count_integration`: 21/22, satu gagal pre-existing juga di kode pra-merge
  (`test_14_no_change_all_matched_behaviour`).
- Browser `dev.localhost:8000` sebagai fixture (bukan akun asli):
  - `/gudang/work-orders`: kartu Krim Kopi, tab Produksi/Riwayat, toggle Bahan Baku/Barang Jadi,
    estimasi 2.322 Pcs dari stok bahan; mobile 390 tanpa overflow, bottom nav 5 item.
  - `/gudang/settings`: seksi Resep produksi + chip, Simpan → "Settings saved", DB terisi
    (`Warehouse App Production Recipe` = BOM-PJ260016-003).
  - `/app/production-plan/new` (Administrator): wizard langkah 1 memuat field **Tanggal Produksi**
    (04-12-2026), langkah 2 kartu mode + "Input item lagi"; konfirmasi menampilkan
    "Tanggal Produksi: 04-12-2026"; baris `po_items` berisi item/BOM/qty/start date.
- Residu: user + sesi + activity log fixture 0, group items 0, production recipes 0, tidak ada
  WO/BOM/Production Plan baru di dev.

## Belum

- Push/merge ke GitHub (menunggu izin user).
- `docker/erp rebuild dev` (image) — verifikasi memakai overlay bind-mount
  `docker/compose.dev.appmount.yaml` karena working tree `pos_next` masih kotor.
- Stack `erpnext-prod` belum disentuh.
