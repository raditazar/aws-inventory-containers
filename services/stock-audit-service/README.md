# stock-audit-service

Layanan kedua pada sistem inventaris (port `8001`). Layanan ini hanya membaca data dari Amazon RDS MySQL yang sama dengan `inventory-api`.

## Tanggung Jawab
- Menampilkan riwayat perubahan stok (`stock_audit_log`) yang ditulis oleh `inventory-api` setiap ada `POST`, `PUT`, atau `DELETE`.
- Menampilkan daftar item dengan stok di bawah ambang batas (low-stock alert).

## Endpoint
| Method & Path | Deskripsi |
| :--- | :--- |
| `GET /health` | Status layanan dan koneksi database |
| `GET /audit?item_id=INV-001&limit=50` | Riwayat perubahan stok, terbaru di atas |
| `GET /alerts/low-stock?threshold=10` | Item dengan `quantity < threshold` |

## Konfigurasi
| Env | Default | Keterangan |
| :--- | :--- | :--- |
| `DATABASE_URL` | `sqlite:///./local.db` | Di AWS diisi string koneksi RDS MySQL lewat `deploy/.env` |
| `LOW_STOCK_THRESHOLD` | `10` | Ambang batas default low-stock |

## Status
Built dan containerized di Week 14. Image di Amazon ECR repository `stock-audit-service`.
