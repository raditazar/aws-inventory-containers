# Deployment Guide (As-Built Week 14): EC2 + Docker + ECR + RDS MySQL

**Target:** AWS Academy Learner Lab, region `us-east-1`
**Services:** `inventory-api` (port 8000) dan `stock-audit-service` (port 8001), keduanya container di satu host EC2, data di Amazon RDS MySQL.

Semua perintah bash dijalankan di terminal **Cloud9** (`InventoryHostEC2`). Perintah PowerShell dijalankan di laptop.

---

## 0. Ringkasan Resource

| Resource | Nama | Catatan |
| :--- | :--- | :--- |
| VPC | `LabVPC` | Bawaan Learner Lab |
| EC2 (Cloud9) | `aws-cloud9-InventoryHostEC2-...` (`t3.small`) | `PublicSubnet1`, SG `sg-0a98606f67348e971` |
| Security Group EC2 | `sg-0a98606f67348e971` | Inbound 8000 dan 8001 dari IP penguji |
| Security Group RDS | `rds-inventory-sg` | Inbound 3306 **hanya** dari SG EC2 |
| RDS | `inventory-db` (MySQL 8.0, `db.t3.micro`) | Private subnet, Public access = No |
| DB Subnet Group | bawaan Learner Lab (`...-dbsubnetgroup-...`) | Private Subnet 1 + Private Subnet 2, tidak dihapus saat cleanup |
| ECR | `inventory-api`, `stock-audit-service` | Private repository |

## 1. Provision RDS (AWS Console)

1. **EC2 > Security Groups > Create security group**: nama `rds-inventory-sg`, VPC `LabVPC`. Inbound: `MySQL/Aurora` port 3306, source = `sg-0a98606f67348e971`. Outbound default.
2. **DB subnet group**: pakai grup bawaan Learner Lab yang sudah berisi Private Subnet 1 dan Private Subnet 2 (cek di RDS > Subnet groups). Kalau isinya bukan private subnet, buat grup baru dari dua private subnet LabVPC.
3. **RDS > Create database**: Standard create, MySQL 8.0, template Free tier (atau Dev/Test), identifier `inventory-db`, master username `admin`, password diketik sendiri (huruf dan angka saja supaya tidak perlu URL-encode).
4. Instance `db.t3.micro`, storage 20 GB gp2, storage autoscaling off, Single-AZ.
5. Connectivity: VPC `LabVPC`, subnet group bawaan lab (private), Public access **No**, VPC security group `rds-inventory-sg` (lepas `default`).
6. Additional configuration: Initial database name `inventory`, backup retention 1 hari, Enhanced Monitoring **off**.
7. Tunggu status `Available`, salin **Endpoint**.

## 2. Buat Repository ECR Kedua

**ECR > Create repository**: Private, nama `stock-audit-service`, scan on push aktif.

## 3. Siapkan Host EC2 (Cloud9)

```bash
cd ~/environment
git clone https://github.com/raditazar/aws-inventory-containers.git 2>/dev/null || (cd aws-inventory-containers && git pull)
cd ~/environment/aws-inventory-containers

sudo systemctl enable --now docker
docker compose version || {
  sudo mkdir -p /usr/local/lib/docker/cli-plugins
  sudo curl -fsSL https://github.com/docker/compose/releases/download/v2.29.7/docker-compose-linux-x86_64 \
    -o /usr/local/lib/docker/cli-plugins/docker-compose
  sudo chmod +x /usr/local/lib/docker/cli-plugins/docker-compose
  docker compose version
}
```

Cek EC2 bisa menjangkau RDS (ganti `<RDS_ENDPOINT>`):

```bash
timeout 5 bash -c "</dev/tcp/<RDS_ENDPOINT>/3306" && echo "RDS reachable"
```

## 4. Build dan Push Image ke ECR

```bash
cd ~/environment/aws-inventory-containers
export AWS_REGION=us-east-1
export ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)
export ECR_REGISTRY=$ACCOUNT_ID.dkr.ecr.$AWS_REGION.amazonaws.com

aws ecr get-login-password --region $AWS_REGION | docker login --username AWS --password-stdin $ECR_REGISTRY

for svc in inventory-api stock-audit-service; do
  docker build -t $svc:v2 services/$svc
  docker tag $svc:v2 $ECR_REGISTRY/$svc:v2
  docker tag $svc:v2 $ECR_REGISTRY/$svc:latest
  docker push $ECR_REGISTRY/$svc:v2
  docker push $ECR_REGISTRY/$svc:latest
done
```

## 5. Konfigurasi Rahasia (`deploy/.env`)

```bash
cd ~/environment/aws-inventory-containers/deploy
cp .env.example .env
nano .env
chmod 600 .env
```

Isi `ECR_REGISTRY` dengan nilai `$ECR_REGISTRY`, lalu `DATABASE_URL=mysql+pymysql://admin:<PASSWORD>@<RDS_ENDPOINT>:3306/inventory`. File ini **tidak** di-commit (`.gitignore`).

## 6. Jalankan Container

```bash
cd ~/environment/aws-inventory-containers/deploy
docker rm -f inventory-api 2>/dev/null
docker compose pull
docker compose up -d
docker compose ps
curl -s localhost:8000/health; echo
curl -s localhost:8001/health; echo
```

Kedua health check harus `"database":"connected"`. Tabel `inventory_items` dan `stock_audit_log` dibuat otomatis oleh `inventory-api` saat start, lalu item `INV-001` di-seed bila tabel kosong.

## 7. Buka Akses Uji

**EC2 > Security Groups > `sg-0a98606f67348e971` > Edit inbound rules**:
- Custom TCP 8000, source **My IP**
- Custom TCP 8001, source **My IP**

Lalu dari laptop (PowerShell):

```powershell
.\tests\run-evidence.ps1 -BaseIp <EC2_PUBLIC_IP> -Mode functional
```

## 8. Update Versi (Rolling Manual)

```bash
git pull
# ulangi langkah 4 (build dan push)
cd deploy && docker compose pull && docker compose up -d
```

Rollback: ubah `IMAGE_TAG` di `.env` ke tag lama lalu `docker compose up -d`.

## 9. Cleanup (setelah semua bukti dan video selesai)

Urutan penting karena ada dependensi antar resource.

1. **RDS > Databases > `inventory-db` > Actions > Delete**: hilangkan centang *Create final snapshot*, centang acknowledgement, ketik `delete me`. Tunggu sampai hilang.
2. DB subnet group bawaan lab **tidak** dihapus karena milik environment Learner Lab.
3. **ECR**: hapus repository `inventory-api` dan `stock-audit-service` (image ikut terhapus).
4. **Cloud9 > Environments**: hapus `InventoryHostEC2`. EC2 instance ikut di-terminate.
5. **EC2 > Security Groups**: hapus `rds-inventory-sg` (setelah RDS benar-benar terhapus).
6. Screenshot halaman RDS, ECR, dan EC2 yang sudah kosong sebagai bukti.
7. Learner Lab: klik **End Lab**.

Alternatif lewat CLI (Cloud9 dihapus paling akhir dari Console karena terminal ada di dalamnya):

```bash
aws rds delete-db-instance --db-instance-identifier inventory-db --skip-final-snapshot --delete-automated-backups
aws rds wait db-instance-deleted --db-instance-identifier inventory-db
aws ecr delete-repository --repository-name inventory-api --force
aws ecr delete-repository --repository-name stock-audit-service --force
aws ec2 delete-security-group --group-id <RDS_SG_ID>
```

## 10. Manajemen Anggaran

- Kode diuji lokal dulu (`pytest`) sebelum lab dinyalakan.
- RDS `db.t3.micro` Single-AZ dan 20 GB, cukup untuk beban demo.
- Selama pengerjaan, akhiri sesi dengan **End Lab** (bukan Reset). Setelah submit, jalankan cleanup penuh di atas.
