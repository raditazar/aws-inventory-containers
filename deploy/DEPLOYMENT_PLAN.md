# Deployment Plan — Track B (EC2 + Docker + ECR)

**Target Environment:** AWS Academy Lab Project (`us-east-1`)  
**Services:** `inventory-api` (built in Week 12), `stock-audit-service` (planned)

---

## 1. Prasyarat Infrastruktur
- Sesi AWS Academy Lab aktif pada region `us-east-1`.
- Amazon ECR private repository bernama `inventory-api`.
- Host komputasi Amazon EC2 (Amazon Linux + Docker Engine) pada `LabVPC` (`PublicSubnet1`).
- Security Group membuka inbound **TCP 8000** untuk pengujian HTTP API (dan SSH/IDE terbatas).

## 2. Tahapan Deployment (Week 12)

### 1. Provision ECR Repository
Membuat private repository `inventory-api` di Amazon ECR (`us-east-1`).

### 2. Autentikasi Docker ke ECR
```bash
ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)
aws ecr get-login-password --region us-east-1 | docker login --username AWS --password-stdin $ACCOUNT_ID.dkr.ecr.us-east-1.amazonaws.com
```

### 3. Build, Tag, dan Push Image
```bash
cd services/inventory-api
docker build -t inventory-api:latest .
docker tag inventory-api:latest $ACCOUNT_[ID.dkr.ecr.us-east-1.amazonaws.com/inventory-api:latest](https://ID.dkr.ecr.us-east-1.amazonaws.com/inventory-api:latest)
docker push $ACCOUNT_[ID.dkr.ecr.us-east-1.amazonaws.com/inventory-api:latest](https://ID.dkr.ecr.us-east-1.amazonaws.com/inventory-api:latest)
```

### 4. Pull & Run Container di EC2
```bash
docker pull $ACCOUNT_[ID.dkr.ecr.us-east-1.amazonaws.com/inventory-api:latest](https://ID.dkr.ecr.us-east-1.amazonaws.com/inventory-api:latest)
docker run -d --name inventory-api -p 8000:8000 --restart unless-stopped $ACCOUNT_[ID.dkr.ecr.us-east-1.amazonaws.com/inventory-api:latest](https://ID.dkr.ecr.us-east-1.amazonaws.com/inventory-api:latest)
```

### 5. Verifikasi Konektivitas
Uji `GET /health` dan 4 endpoint CRUD (`POST`, `GET`, `PUT`, `DELETE /items`) melalui Public IP EC2 pada port `8000`.

## 3. Rencana Pengembangan Lanjutan (Post-Week 12)
- Membangun container image untuk `stock-audit-service` dan menambahkannya ke Amazon ECR.
- Menghubungkan kedua layanan ke Amazon RDS MySQL di *private subnet* menggunakan *environment variables*.
- Mengaktifkan logging terpusat ke Amazon CloudWatch dan reverse proxy / Application Load Balancer.

## 4. Manajemen Anggaran & Cleanup
- Seluruh pengujian kode dilakukan di lokal sebelum menyalakan lab AWS.
- Setelah bukti tangkapan layar dan output konektivitas diambil, jalankan **End Lab** (bukan Reset) untuk menghentikan konsumsi kredit sambil mempertahankan seluruh konfigurasi resource.