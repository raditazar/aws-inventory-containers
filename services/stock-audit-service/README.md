# stock-audit-service (Planned Service)

## Peran Layanan
Layanan sekunder terpisah dalam arsitektur *microservices* inventaris yang direncanakan untuk iterasi lanjutan.

## Tanggung Jawab Terencana
- Mencatat riwayat perubahan stok (*audit log*: `item_id`, `previous_qty`, `new_qty`, `changed_at`) setiap kali `inventory-api` memproses operasi `POST`, `PUT`, atau `DELETE`.
- Memicu peringatan stok rendah (*low-stock alert*) ketika `quantity` turun di bawah ambang batas minimum.
- Berjalan sebagai kontainer terpisah di port internal `8001` dengan koneksi ke Amazon RDS MySQL di *private subnet*.

## Status
Hanya `inventory-api` yang dibangun menjadi Docker image dan diuji konektivitasnya di AWS.