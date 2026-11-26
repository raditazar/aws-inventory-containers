# Serverless/Containerized Inventory Service — AWS Track B (Containers)

**Nama:** Raditya Azhar Ananta 
**NIM:** 24/539913/TK/59881
**Mata Kuliah:** Cloud Computing - Week 12
**Track:** Track B - Containers (Amazon EC2 + Docker + Amazon ECR)  
**Use Case:** Inventory Management System  

---

## 1. Gambaran Umum Proyek
Proyek ini merupakan perancangan arsitektur dan penyiapan infrastruktur awal berbasis kontainer di AWS (`us-east-1`) untuk sistem manajemen inventaris. Arsitektur dirancang menggunakan pola *microservices* dengan minimal dua layanan terencana (*planned services*) dan satu *container image* yang dibangun serta diuji konektivitasnya di AWS pada tahap ini.

## 2. Planned Services
| Service | Status (Week 12) | Deskripsi |
| :--- | :--- | :--- |
| `inventory-api` | **Built & Containerized** | REST API berbasis Python (FastAPI) yang menangani operasi CRUD data inventaris dan *health check*. |
| `stock-audit-service` | **Planned** | Layanan sekunder untuk pencatatan riwayat perubahan stok (*audit trail*) dan peringatan stok rendah. |

## 3. Data Entity (`InventoryItem`)
| Field | Type | Keterangan |
| :--- | :--- | :--- |
| `item_id` | String | Identifier unik item (contoh: `INV-001`) |
| `name` | String | Nama barang |
| `category` | String | Kategori barang (contoh: `Electronics`) |
| `quantity` | Integer | Jumlah stok saat ini (`>= 0`) |
| `unit_price` | Float | Harga satuan barang (`>= 0`) |
| `updated_at` | String | Timestamp pembaruan terakhir (ISO-8601) |

## 4. CRUD Endpoints (`inventory-api`)
| Operasi | Method & Path | Deskripsi |
| :--- | :--- | :--- |
| Health Check | `GET /health` | Memverifikasi status kontainer & konektivitas layanan |
| Create | `POST /items` | Menambahkan item inventaris baru |
| Read | `GET /items/{item_id}` | Mengambil detail satu item berdasarkan `item_id` |
| Update | `PUT /items/{item_id}` | Memperbarui informasi atau stok item |
| Delete | `DELETE /items/{item_id}` | Menghapus item dari inventaris |

## 5. Struktur Repositori
```text
aws-inventory-containers/
├── docs/                        # Diagram arsitektur & Design Brief
├── deploy/                      # Deployment plan & konfigurasi infrastruktur
├── services/
│   ├── inventory-api/           # Starter code FastAPI + Dockerfile (Built)
│   └── stock-audit-service/     # Placeholder layanan audit (Planned)
├── .gitignore
└── README.md

## 6. Status Progres
- [x] Inisialisasi repositori dan penguncian scope (Track B - Inventory)
- [x] Diagram arsitektur & Design Brief
- [ ] Starter code inventory-api, Dockerfile, & Deployment Plan
- [ ] Provisioning AWS (ECR + EC2), push image, dan bukti konektivitas
