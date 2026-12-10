# Naskah Video Demo (target 4 menit 30 detik)

Persiapan sebelum rekam:
- Lab sudah Start, semua container `Up`, RDS `Available`.
- Tab browser terbuka: AWS Console (EC2, Security Groups, RDS, ECR), Swagger `http://<IP>:8000/docs`, README di GitHub.
- PowerShell di folder repo, Cloud9 terminal terbuka.
- Rekam dengan OBS atau Xbox Game Bar (`Win + Alt + R`), resolusi 1080p, mikrofon aktif.

---

## 0:00 sampai 0:30 Pembukaan
**Layar:** README di GitHub, bagian judul.
**Ucapan:** "Halo, saya Raditya Azhar Ananta, NIM 24/539913/TK/59881. Ini demo final project Cloud Computing Track B: sistem manajemen inventaris berbasis container di AWS. Ada dua microservice, inventory-api untuk CRUD dan stock-audit-service untuk audit trail dan peringatan stok rendah."

## 0:30 sampai 1:30 Arsitektur dan Trade-off
**Layar:** `docs/architecture-diagram-asbuilt.png`.
**Ucapan (poin):**
- Image dibangun di Cloud9 lalu di-push ke Amazon ECR private. Login ECR memakai token sementara dari IAM lab, jadi tidak ada access key di repo.
- Kedua container jalan dengan Docker Compose di satu EC2 `t3.small` pada public subnet.
- Data disimpan di Amazon RDS MySQL pada private subnet, tidak punya IP publik.
- Security Group RDS hanya menerima port 3306 dari Security Group EC2. Port aplikasi hanya dibuka untuk IP saya.
- Trade-off: EC2 + Compose dipilih karena murah dan sederhana untuk dua container, tapi scaling dan patching saya urus sendiri. ECS Fargate dengan ALB lebih otomatis tapi lebih mahal. RDS Single-AZ dipilih demi kredit lab, untuk produksi sebaiknya Multi-AZ. MySQL dipilih dibanding DynamoDB karena relasi item dan audit log serta query stok di bawah ambang lebih natural di SQL.

## 1:30 sampai 2:30 Walkthrough AWS Console
**Layar dan ucapan singkat per halaman:**
1. **EC2 > Instances:** instance `InventoryHostEC2` running, tunjukkan Public IP dan subnet.
2. **Security Groups:** SG EC2 (8000 dan 8001 My IP), SG `rds-inventory-sg` (3306 source SG EC2).
3. **RDS > inventory-db > Connectivity:** endpoint, private subnet, `Publicly accessible: No`.
4. **ECR:** repository `inventory-api` dan `stock-audit-service`, tag `v2` dan `latest`.
5. **Cloud9 terminal:** `docker compose ps` menunjukkan dua container `Up (healthy)`.

## 2:30 sampai 3:30 Demo Aplikasi
**Layar:** PowerShell.
```powershell
.\tests\run-evidence.ps1 -BaseIp <IP> -Mode functional
```
**Ucapan:** jelaskan sambil output berjalan: create INV-002, update stok 15 ke 4, audit mencatat CREATE dan UPDATE, low-stock alert memunculkan INV-002, lalu delete dan GET jadi 404.
Lalu buka Swagger `/docs` sebentar dan jalankan `-Mode security` untuk menunjukkan input negatif ditolak 422.

## 3:30 sampai 4:20 Persistensi dan Recovery
**Layar:** Cloud9 dan PowerShell berdampingan.
1. `sudo kill -9` pada PID proses `inventory-api` (simulasi crash), lalu `docker ps`: container hidup lagi otomatis karena restart policy dan `RestartCount` bertambah.
2. `docker compose down && docker compose up -d`, lalu `-Mode persist-check`: INV-100 masih ada karena data di RDS, bukan di container.
3. Putus jaringan DB dengan `iptables`, `-Mode health` menunjukkan 503 tanpa crash, pulihkan rule, health kembali 200.

## 4:20 sampai 4:45 Penutup
**Layar:** README bagian Cleanup.
**Ucapan:** "Semua kredensial ada di file .env di EC2 dan tidak masuk Git. Setelah video ini, RDS, repository ECR, environment Cloud9, dan security group tambahan saya hapus sesuai langkah cleanup di README. Terima kasih."

---

Setelah rekam: upload ke YouTube (Unlisted) atau Google Drive (Anyone with the link: Viewer), cek link di jendela incognito, lalu masukkan link ke README dan `docs/submission-week14.html`.
