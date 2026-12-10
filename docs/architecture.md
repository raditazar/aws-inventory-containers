# Architecture (As-Built Week 14): Track B Containers

Diagram PNG: [`architecture-diagram-asbuilt.png`](architecture-diagram-asbuilt.png). Diagram rencana Week 12 tetap disimpan di [`architecture-diagram.png`](architecture-diagram.png) sebagai pembanding.

```mermaid
flowchart TB
    subgraph Client["Client dan Developer"]
        User["API Tester<br/>PowerShell / Browser Swagger"]
        Dev["Developer<br/>GitHub repo + Cloud9"]
    end

    subgraph AWS["AWS Cloud us-east-1"]
        IAM["IAM LabRole<br/>token sementara ECR"]
        ECR["Amazon ECR private<br/>inventory-api:v2<br/>stock-audit-service:v2"]

        subgraph VPC["LabVPC"]
            IGW["Internet Gateway"]
            subgraph Pub["PublicSubnet1"]
                subgraph SGEC2["SG EC2: TCP 8000, 8001 dari IP penguji"]
                    subgraph EC2["EC2 t3.small Amazon Linux 2 + Docker Compose"]
                        C1["inventory-api :8000<br/>FastAPI CRUD + audit write"]
                        C2["stock-audit-service :8001<br/>audit trail + low-stock"]
                    end
                end
            end
            subgraph Priv["Private Subnets 1 dan 2"]
                subgraph SGRDS["SG RDS: TCP 3306 hanya dari SG EC2"]
                    RDS[("Amazon RDS MySQL 8.0<br/>db.t3.micro, inventory<br/>inventory_items + stock_audit_log")]
                end
            end
        end
    end

    User -- "HTTP :8000 / :8001" --> IGW --> C1
    IGW --> C2
    C1 -- "SQL read/write :3306" --> RDS
    C2 -- "SQL read-only :3306" --> RDS
    Dev -- "docker build + push" --> ECR
    IAM -. "get-login-password" .-> ECR
    ECR -- "docker compose pull" --> EC2
```

## Alur Request
1. Client memanggil `inventory-api` di `http://<EC2_PUBLIC_IP>:8000`. Security Group hanya mengizinkan IP penguji.
2. Setiap `POST`, `PUT`, `DELETE` menulis perubahan item dan satu baris `stock_audit_log` dalam satu transaksi ke RDS.
3. `stock-audit-service` membaca tabel yang sama untuk `GET /audit` dan `GET /alerts/low-stock`.
4. RDS berada di private subnet tanpa IP publik. Port 3306 hanya menerima koneksi dari Security Group EC2.

## Alur Build dan Deploy
1. Kode di GitHub ditarik ke Cloud9 (`git pull`).
2. `docker build` lalu `docker push` ke ECR memakai token sementara dari IAM lab (tidak ada access key di repo).
3. `docker compose pull && up -d` di EC2. Kredensial DB disuntik lewat `deploy/.env` (izin `600`, di-ignore Git).

## Perubahan dari Rencana Week 12
| Komponen | Week 12 | Week 14 (as-built) |
| :--- | :--- | :--- |
| Penyimpanan | In-memory dict | Amazon RDS MySQL di private subnet |
| `stock-audit-service` | Planned | Built, container kedua di port 8001 |
| Orkestrasi | `docker run` manual | Docker Compose, `restart: unless-stopped` |
| Akses inbound | 8000 dari mana saja | 8000/8001 dari IP penguji saja |
| Container user | root | user non-root `appuser` (uid 10001) + HEALTHCHECK |
| CloudWatch | Planned | Tetap planned (log via `docker logs`, rotasi json-file) |
