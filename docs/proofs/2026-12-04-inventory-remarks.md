# Bukti remarks otomatis Inventory (produksi & serah terima)

Tanggal: 2026-12-04. Permintaan user: di Inventory Movements, remarks otomatis
untuk serah terima produksi dan warehouse app, contoh
`Dough Keju Produksi 1 Desember 2026 (Adon 2)`, dan satu Stock Entry bisa
memuat beberapa adonan — patokannya nomor Adonan ke di Work Order.

## Yang berubah

1. `warehouse_app/warehouse_app/inventory.py`
   - `_production_rows`: satu query UNION membaca Work Order di balik Stock Entry:
     sisi **Material Transfer** lewat `Material Request Item.custom_work_order`
     (alur serah terima) dan sisi **Manufacture** lewat `Stock Entry.work_order`
     (alur halaman Production gudang).
   - `_production_remark_label`: `"<item> Produksi <d Bulan yyyy> (Adon <n>)"`,
     nama bulan Indonesia (bukan locale UI).
   - `_adonan_text`: nomor adonan diringkas jadi rentang (`1-3, 5`); 0 dibuang.
   - `_production_remarks`: per Stock Entry, digabung per item+tanggal.
   - `_movement_remarks`: baris Movements adalah agregat item+gudang, jadi
     adonan lintas Stock Entry pada tanggal produksi yang sama digabung, dan
     hanya tanggal terbaru yang ditulis plus `(+N tanggal lain)` agar satu
     baris tidak menumpuk puluhan label.
   - `_voucher_remarks`: label turunan Work Order menang atas `remarks` dokumen
     untuk Stock Entry produksi/serah terima; remarks dokumen tetap dipakai
     untuk transaksi lain.
   - Kolom `Remarks` ditambahkan ke export Inventory Movements.
2. `frontend/src/pages/InventoryPage.vue`: remarks tampil di kolom Item Name
   (Movements) dan Reference (Stock Cards); gaya `.inv-remarks` dipindah dari
   dialog ke style non-scoped halaman (sebelumnya tabel induk tidak punya
   style-nya).

Tidak ada field/doctype baru, tidak ada penulisan ke dokumen: remarks dihitung
saat baca sehingga transaksi lama ikut tampil.

## Verifikasi

- Unit: `python3 -m pytest warehouse_app/tests/test_inventory_remarks.py -q`
  → **17 passed** (ringkasan adonan, label, multi-adonan satu SE, multi-item,
  penggabungan lintas SE per tanggal, batas tanggal, precedence remarks).
  Bersama `test_inventory_company.py` → **31 passed**.
  Regresi lain: `test_sr_uom/pytest` hijau; kegagalan
  `test_partial_picker::test_fractional_display_uom_non_rounding` terbukti
  pre-existing (gagal juga pada kode tanpa perubahan ini).
- Data `dev.localhost` lewat `bench execute`:
  - `SE-MTF-261120004` (4 WO, Dough Ropi Coklat) →
    `Dough Ropi Coklat Produksi 19 November 2026 (Adon 12-13, 15-16)`.
  - `SE-MTF-261120007` (6 WO) → `Dough Croissant Produksi 19 November 2026 (Adon 1-6)`.
  - `SE-MTF-261120008` (2 WO) → `Dough Ropi Coklat Produksi 19 November 2026 (Adon 11, 14)`.
- Endpoint `inventory.movements` (Nov 2026, item PJ260014): 2 baris
  (Cold Storage Produksi + Gudang Barang Jadi) memuat
  `Dough Ropi Keju Produksi 20 November 2026 (Adon 1-2) (+15 tanggal lain)`.
  `inventory.stock_cards` periode sama: 18 baris dokumen dengan remarks per SE.
  Item non-produksi (ATK) tidak mendapat remarks.
- Export CSV Movements: header berakhir `Remarks` dan baris berisi label
  (`http=200`, 3997 byte).
- Browser `dev.localhost:8000/gudang/inventory` (Administrator fixture):
  tab Inventory Movements, filter Custom 01-11-2026 s/d 30-11-2026, cari
  "Dough Ropi Keju" → kartu remarks tampil di dua baris; tab Stock Cards →
  18 remarks per dokumen.
- Performa (site dev, 20 baris): movements 30 hari 1938 ms; tanpa perubahan
  (git stash) 2455 ms; stock_cards 344 ms vs 228 ms. Halaman Movements memang
  domain query window — bukan regresi dari remarks.
