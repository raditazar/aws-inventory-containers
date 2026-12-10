# Testing Evidence (Week 14)

Target: EC2 `34.235.122.90` (Public IP saat uji, 10 Desember 2026) port 8000 (`inventory-api`) dan 8001 (`stock-audit-service`), database Amazon RDS MySQL `inventory-db`.
Log mentah tersimpan di [`evidence/logs/`](evidence/logs/). Semua uji dijalankan pada 10 Desember 2026.

## 1. Uji Otomatis Lokal (pytest)

```powershell
.\.venv\Scripts\python -m pytest tests -q
```

Hasil: `8 passed` (CRUD, 409 duplikat, 422 validasi, 404, audit CREATE/UPDATE/DELETE, low-stock, data terbaca oleh koneksi baru).

## 2. Uji Fungsional API di AWS

```powershell
.\tests\run-evidence.ps1 -BaseIp <EC2_PUBLIC_IP> -Mode functional
```

| No | Skenario | Ekspektasi | Hasil | Bukti |
| :-- | :-- | :-- | :-- | :-- |
| F1 | `GET /health` kedua service | 200, `database: connected` | PASS, kedua service connected | `06-compose-health.png`, log functional |
| F2 | `GET /items` | 200, berisi `INV-001` | PASS, 200 berisi INV-001 | log functional |
| F3 | `POST /items` INV-002 | 201 | PASS, 201 | log functional |
| F4 | `GET /items/INV-002` | 200 | PASS, 200 | log functional |
| F5 | `PUT /items/INV-002` quantity 15 ke 4 | 200 | PASS, quantity 4 | log functional |
| F6 | `GET /audit?item_id=INV-002` | CREATE lalu UPDATE (15 ke 4) | PASS, UPDATE 15 ke 4 lalu CREATE | log functional |
| F7 | `GET /alerts/low-stock` | INV-002 muncul (4 < 10) | PASS, INV-002 quantity 4 | log functional |
| F8 | `DELETE /items/INV-002` lalu GET | 200 lalu 404 | PASS, 200 lalu 404 | log functional |
| F9 | Swagger UI `/docs` | Tampil semua endpoint | PASS, respons 200 dari RDS | `07-swagger-ui.png` |

## 3. Uji Persistensi Data

Data harus bertahan walaupun container dihapus dan host EC2 di-reboot, karena state hanya ada di RDS.

| No | Langkah | Ekspektasi | Hasil | Bukti |
| :-- | :-- | :-- | :-- | :-- |
| P1 | Laptop: `run-evidence.ps1 -Mode persist-seed` (buat INV-100) | 201 | PASS, 201 | log persist-seed |
| P2 | Cloud9: `cd deploy && docker compose down && docker compose up -d` (container lama dihapus, dibuat ulang dari image ECR) | Container ID baru | PASS, ID `c99598b086c0`/`e74c08815895` menjadi `e1b4aebeec11`/`5e73d8f7b0d6` | `08-compose-recreate.png` |
| P3 | Laptop: `run-evidence.ps1 -Mode persist-check` | INV-100 masih ada, audit CREATE ada | PASS, INV-100 dan audit CREATE masih ada | log persist-check |
| P4 | Console EC2: **Instance state > Reboot instance**, tunggu 2 menit, buka ulang Cloud9, `docker ps` | Kedua container `Up` otomatis (restart policy + docker enabled) | PASS, uptime 0 menit, container Up otomatis, IP tetap | `09-after-reboot.png` |
| P5 | Laptop: `run-evidence.ps1 -Mode persist-check` | INV-100 masih ada | PASS, INV-100 masih ada | log persist-check kedua |

Catatan: Public IP EC2 tidak berubah saat reboot. IP berubah saat instance stop lalu start (misalnya setelah Cloud9 hibernate), sehingga IP Week 12 (`18.232.79.248`) berbeda dengan IP Week 14.

## 4. Uji Keamanan

| No | Skenario | Cara | Ekspektasi | Hasil | Bukti |
| :-- | :-- | :-- | :-- | :-- | :-- |
| S1 | Validasi input | `run-evidence.ps1 -Mode security` | quantity negatif dan field kosong ditolak 422, duplikat 409, `limit=99999` ditolak 422 | PASS, 422, 422, 409, 422 | log security |
| S2 | SQL injection pada path | Termasuk di mode security (`' OR 1=1--`) | 404, tidak bocor data (ORM parameterized) | PASS, 404 | log security |
| S3 | RDS tidak publik | Console RDS > Connectivity | `Publicly accessible: No`, subnet private | PASS, Publicly accessible No, 2 private subnet | `10-rds-connectivity.png` |
| S4 | Port DB tertutup dari internet | Laptop: `Test-NetConnection <RDS_ENDPOINT> -Port 3306` | `TcpTestSucceeded : False` | PASS, endpoint resolve ke IP private `10.16.40.153`, TCP False | `11-rds-port-blocked.png` |
| S5 | SG least privilege | Console SG RDS dan SG EC2 | 3306 hanya dari SG EC2, 8000/8001 hanya My IP | PASS, 3306 dari `sg-0a98...`, 8000/8001 dari `/32` | `12a-sg-rds.png`, `12b-sg-ec2.png` |
| S6 | Container non-root | Cloud9: `docker exec inventory-api id` | `uid=10001(appuser)` | PASS, `uid=10001(appuser)` di kedua container | `13-nonroot-secret-scan.png` |
| S7 | Tidak ada kredensial di repo | Laptop: `git grep -niE "password=\|secret_access\|aws_access_key\|AKIA"` | Hanya placeholder di `.env.example` dan dokumen | PASS, hanya baris dokumentasi (match biner PNG bukan teks) | `13-nonroot-secret-scan.png` |
| S8 | `.env` terlindungi | Cloud9: `ls -l deploy/.env` dan `git check-ignore deploy/.env` | `-rw-------`, ter-ignore | PASS, `-rw-------`, ter-ignore `.gitignore:10` | `13-nonroot-secret-scan.png` |

## 5. Uji Failure dan Recovery

| No | Skenario Kegagalan | Cara | Ekspektasi Recovery | Hasil | Bukti |
| :-- | :-- | :-- | :-- | :-- | :-- |
| R1 | Proses container crash | Cloud9: `sudo kill -9 $(docker inspect -f '{{.State.Pid}}' inventory-api)` lalu `docker ps` dan `RestartCount` | Docker menyalakan ulang otomatis (`restart: unless-stopped`), `/health` 200 lagi | PASS, Exited lalu Up otomatis, `RestartCount` naik, health 200 | `14-container-kill-recovery.png` |
| R2 | Jaringan ke database putus | Cloud9: `sudo iptables -I DOCKER-USER -p tcp --dport 3306 -j REJECT --reject-with tcp-reset`. Laptop: `run-evidence.ps1 -Mode health` dan buka `/items` | API **tidak crash**, `/health` balas 503 `database: unreachable`, `/items` balas 503 | PASS, `/items` 503, health 503 `unreachable` di kedua service | `15-db-outage-recovery.png`, log health |
| R3 | Pemulihan koneksi DB | Cloud9: `sudo iptables -D DOCKER-USER -p tcp --dport 3306 -j REJECT --reject-with tcp-reset`, lalu `-Mode health` lagi | Kembali 200 tanpa restart container (`pool_pre_ping`) | PASS, kembali 200 `connected` tanpa restart | `15-db-outage-recovery.png`, log health kedua |
| R4 | Host reboot | Sama dengan P4 | Container naik otomatis, data utuh | PASS, sama dengan P4 | `09-after-reboot.png` |

Catatan R2: pemutusan dilakukan dengan firewall host (rantai `DOCKER-USER`) karena Security Group bersifat stateful. Menghapus rule SG tidak memutus koneksi yang sudah terbuka di connection pool, sehingga hasil uji tidak konsisten.

Catatan R1: crash disimulasikan dengan membunuh proses aplikasi langsung dari host. `docker kill` dan `docker stop` tidak dipakai karena Docker mencatat keduanya sebagai penghentian manual oleh user, sehingga restart policy `unless-stopped` memang tidak menyalakan ulang container (sudah dicoba dan terbukti).

## 6. Bukti Cleanup

| No | Resource | Bukti |
| :-- | :-- | :-- |
| C1 | RDS `inventory-db` Deleting, repository ECR kosong, `rds-inventory-sg` terhapus, environment Cloud9 (EC2) terhapus | `16-cleanup.png` |

Resource bawaan Learner Lab yang tidak dibuat dalam proyek ini (`supplierdb`, `MonolithicAppServer`, `DBSecurityGroup`, DB subnet group bawaan) tidak dihapus.

## 7. Bukti Deployment

| No | Bukti | File |
| :-- | :-- | :-- |
| D1 | Kedua container `Up (healthy)` dan health check `database: connected` | `06-compose-health.png` |
| D2 | Repository ECR berisi image `v2` dan `latest` kedua service | `17-ecr-images.png` |
