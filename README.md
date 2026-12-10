# Containerized Inventory Management System on AWS

**Nama:** Raditya Azhar Ananta
**NIM:** 24/539913/TK/59881
**Mata Kuliah:** Cloud Computing, Final Project Week 14
**Track:** Track B, Containers (Amazon EC2 + Docker + Amazon ECR + Amazon RDS)
**Region:** `us-east-1` (AWS Academy Learner Lab)

**Video demo:** https://drive.google.com/drive/folders/1UAwqgHWotKmlIeIwoK-i-KUYOmaElSqx?usp=sharing
**Repository:** https://github.com/raditazar/aws-inventory-containers

---

## 1. Ringkasan
Backend sistem inventaris berbasis dua microservice dalam container Docker. Image disimpan di Amazon ECR, dijalankan dengan Docker Compose di satu host Amazon EC2, dan data disimpan permanen di Amazon RDS MySQL pada private subnet. Setiap perubahan stok otomatis tercatat di audit log dan bisa dipantau lewat layanan kedua.

## 2. Arsitektur As-Built

![As-built architecture](docs/architecture-diagram-asbuilt.png)

Detail alur dan perbandingan dengan rencana Week 12 ada di [docs/architecture.md](docs/architecture.md).

## 3. Layanan AWS yang Digunakan

| Layanan | Peran | Alasan dan Trade-off |
| :--- | :--- | :--- |
| **Amazon EC2** (`t3.small`, via Cloud9) | Host Docker untuk kedua container | Kontrol penuh atas runtime dan murah untuk 2 container kecil. Trade-off: scaling, patching OS, dan restart host diurus sendiri, berbeda dengan ECS Fargate yang terkelola. |
| **Amazon ECR** (private) | Registry image `inventory-api` dan `stock-audit-service` | Terintegrasi dengan IAM sehingga login memakai token sementara, tanpa Docker Hub publik. Trade-off: biaya storage kecil per GB. |
| **Amazon RDS MySQL 8.0** (`db.t3.micro`, Single-AZ) | Penyimpanan permanen item dan audit log | Backup otomatis, patching terkelola, data aman meskipun container atau EC2 dihapus. Trade-off: Single-AZ dipilih demi kredit lab, sehingga belum tahan kegagalan AZ (Multi-AZ adalah langkah produksi). DynamoDB dipertimbangkan, tetapi relasi item dan audit log serta query `quantity < threshold` lebih natural di SQL. |
| **Amazon VPC** (`LabVPC`) | Public subnet untuk EC2, private subnet untuk RDS | Database tidak punya IP publik sama sekali. |
| **Security Groups** | Firewall stateful per resource | SG EC2 membuka 8000/8001 hanya untuk IP penguji. SG RDS membuka 3306 hanya dari SG EC2 (referensi SG, bukan CIDR). |
| **IAM** (LabRole / kredensial sementara Cloud9) | Autentikasi push/pull ECR | Tidak ada access key statis di kode, Dockerfile, atau repo. |

Alternatif yang tidak dipilih: **ECS Fargate + ALB** (lebih skalabel, tetapi biaya ALB dan kompleksitas task definition tidak sebanding untuk skala demo), **Lambda + API Gateway** (bukan Track B).

## 4. Microservices dan Endpoint

### `inventory-api` (port 8000)
| Method & Path | Deskripsi | Respons |
| :--- | :--- | :--- |
| `GET /health` | Status service dan koneksi RDS | `200` ok, `503` bila DB tidak terjangkau |
| `GET /items` | Daftar semua item | `200` |
| `POST /items` | Tambah item, tulis audit `CREATE` | `201`, `409` duplikat, `422` validasi |
| `GET /items/{item_id}` | Detail item | `200`, `404` |
| `PUT /items/{item_id}` | Ubah item, tulis audit `UPDATE` | `200`, `404`, `422` |
| `DELETE /items/{item_id}` | Hapus item, tulis audit `DELETE` | `200`, `404` |
| `GET /docs` | Swagger UI | `200` |

### `stock-audit-service` (port 8001)
| Method & Path | Deskripsi |
| :--- | :--- |
| `GET /health` | Status service dan koneksi RDS |
| `GET /audit?item_id=&limit=50` | Riwayat perubahan stok terbaru |
| `GET /alerts/low-stock?threshold=10` | Item dengan stok di bawah ambang |

### Entitas Data
`inventory_items`: `item_id` (PK), `name`, `category`, `quantity >= 0`, `unit_price >= 0`, `updated_at` (UTC).
`stock_audit_log`: `id`, `item_id`, `action` (CREATE/UPDATE/DELETE), `previous_qty`, `new_qty`, `changed_at`.

## 5. Struktur Repositori
```text
aws-inventory-containers/
├── services/
│   ├── inventory-api/          # FastAPI + SQLAlchemy, Dockerfile, requirements.txt
│   └── stock-audit-service/    # FastAPI read-only audit service, Dockerfile
├── deploy/
│   ├── docker-compose.yml      # Menjalankan 2 container dari image ECR
│   ├── .env.example            # Template konfigurasi (tanpa rahasia)
│   └── DEPLOYMENT_PLAN.md      # Langkah deployment dan cleanup lengkap
├── tests/
│   ├── test_api.py             # Pytest (SQLite) untuk CRUD, validasi, audit
│   └── run-evidence.ps1        # Uji endpoint ke EC2, log ke docs/evidence/logs
└── docs/
    ├── architecture.md         # Diagram as-built dan alur
    ├── testing.md              # Hasil uji fungsional, persistensi, keamanan, recovery
    ├── video-script.md         # Naskah demo
    └── evidence/               # Screenshot dan log bukti
```

## 6. Menjalankan Lokal
```powershell
python -m venv .venv
.\.venv\Scripts\pip install -r services\inventory-api\requirements.txt pytest httpx
.\.venv\Scripts\python -m pytest tests -q
```
Tanpa `DATABASE_URL`, kedua service memakai SQLite lokal sehingga bisa dicoba tanpa AWS.

## 7. Deployment ke AWS (ringkas)
Langkah lengkap dengan perintah siap salin ada di [deploy/DEPLOYMENT_PLAN.md](deploy/DEPLOYMENT_PLAN.md).
1. Buat SG `rds-inventory-sg` (3306 dari SG EC2), pakai DB subnet group private bawaan lab, lalu RDS MySQL `inventory-db` dengan Public access = No.
2. Buat repository ECR `stock-audit-service`.
3. Di Cloud9: `git pull`, login ECR, build dan push kedua image (`v2` dan `latest`).
4. Isi `deploy/.env` dari `.env.example` (`chmod 600`), lalu `docker compose up -d`.
5. Buka port 8000/8001 di SG EC2 untuk IP penguji, uji dengan `tests/run-evidence.ps1`.

## 8. Pengujian
Ringkasan hasil di [docs/testing.md](docs/testing.md): uji fungsional semua endpoint, persistensi (container dibuat ulang dan EC2 reboot), keamanan (validasi input, RDS tidak publik, SG, non-root, tanpa kredensial di repo), serta failure/recovery (container di-kill, koneksi DB diputus lalu pulih).

## 9. Cleanup
Setelah bukti dan video selesai, urutan penghapusan:
1. Hapus RDS `inventory-db` tanpa final snapshot (DB subnet group bawaan lab dibiarkan).
2. Hapus repository ECR `inventory-api` dan `stock-audit-service`.
3. Hapus environment Cloud9 `InventoryHostEC2` (EC2 ikut ter-terminate).
4. Hapus SG `rds-inventory-sg`.
5. **End Lab**.

Detail dan versi CLI ada di bagian Cleanup [deploy/DEPLOYMENT_PLAN.md](deploy/DEPLOYMENT_PLAN.md#9-cleanup-setelah-semua-bukti-dan-video-selesai).

## 10. Keamanan Kredensial
- Tidak ada Access Key, Secret Key, atau password di kode dan dokumen. Password RDS hanya ada di `deploy/.env` pada EC2.
- `.gitignore` mengabaikan `.env`, `*.pem`, `*.ppk`, `.aws/`.
- Pengecekan sebelum push: `git grep -niE "password=|secret|aws_access_key|AKIA"` hanya menemukan placeholder.

## 11. Riwayat Progres
- [x] Week 12: scope, diagram, design brief, `inventory-api` di EC2 + ECR
- [x] Week 14: persistensi RDS, `stock-audit-service`, Docker Compose, hardening container
- [x] Week 14: pengujian fungsional, persistensi, keamanan, failure/recovery
- [x] Week 14: dokumentasi as-built, video demo, cleanup resource
