```markdown
# Design Brief - Containerized Inventory Management API (AWS Track B)

**Nama:** Raditya Azhar Ananta | **NIU:** 24/539913/TK/59881 | **Tanggal:** 26 November 2026  
**Track:** Track B - Containers (Amazon EC2 + Docker + Amazon ECR) | **Region:** `us-east-1`

---

## 1. Use Case & Latar Belakang
Sistem ini dirancang sebagai backend **Inventory Management System** untuk mencatat, memantau, dan memperbarui data stok barang operasional secara terpusat. Pendekatan berbasis kontainer dipilih agar aplikasi bersifat portabel (*consistent runtime* antara lingkungan lokal dan cloud), mudah diisolasi per layanan, serta siap dikembangkan menuju arsitektur *microservices* yang dapat diskalakan secara independen di iterasi berikutnya.

## 2. Pemilihan Track
Proyek ini menggunakan **Track B (Containers: Amazon EC2 + Docker + Amazon ECR)**. Pemilihan ini mempertimbangkan dua faktor utama: (1) kebutuhan portabilitas aplikasi yang tidak bergantung pada konfigurasi OS host secara manual, dan (2) efisiensi anggaran AWS Academy Lab karena hanya memanfaatkan satu instans komputasi ringan serta penyimpanan registry kontainer berukuran kecil tanpa menjalankan layanan database terkelola secara terus-menerus pada tahap *initial setup*.

Arsitektur dirancang dengan **dua layanan terencana (*planned services*)**:
1. **`inventory-api`:** Layanan REST API utama berbasis Python (FastAPI + Uvicorn) yang melayani operasi CRUD inventaris serta endpoint `/health`. Penyimpanan menggunakan *in-memory store* untuk memvalidasi konektivitas kontainer dan alur registry ECR secara cepat dan hemat biaya.
2. **`stock-audit-service`:** Layanan sekunder terpisah yang bertugas mencatat *audit trail* setiap perubahan kuantitas stok dan memicu peringatan ketika stok turun di bawah ambang batas minimum.

## 3. Arsitektur, Jaringan, dan Keamanan (IAM)
* **Jaringan (Amazon VPC):** Instans host EC2 ditempatkan pada `PublicSubnet1` di dalam `LabVPC` agar dapat menerima lalu lintas uji HTTP melalui Internet Gateway. Pada fase produksi lanjutan, lapisan persistensi (Amazon RDS MySQL) direncanakan berada di *private subnet* tanpa akses internet publik.
* **Security Group:** Lalu lintas masuk (*inbound*) pada instans EC2 dibatasi secara eksplisit hanya pada port TCP `8000` untuk layanan `inventory-api` (serta akses administrasi/IDE yang terisolasi).
* **IAM & Keamanan Kredensial:** Autentikasi *push/pull* ke private repository **Amazon ECR** dilakukan menggunakan token sementara yang dihasilkan via AWS CLI (`aws ecr get-login-password`) berbasis peran/kredensial IAM lingkungan lab (*least-privilege*, tanpa *hardcoded access keys* di dalam `Dockerfile` maupun repositori Git).

## 4. Entitas Data (`InventoryItem`)
Sistem mengelola satu entitas inti bernama **`InventoryItem`** dengan skema berikut:

| Atribut | Tipe Data | Validasi / Aturan | Contoh Nilai |
| :--- | :--- | :--- | :--- |
| `item_id` | `string` | Wajib, unik (Primary Identifier) | `"INV-001"` |
| `name` | `string` | Wajib, minimal 1 karakter | `"HDMI Cable 2m"` |
| `category` | `string` | Wajib, kategori barang | `"Accessories"` |
| `quantity` | `integer` | Wajib, bilangan bulat `>= 0` | `25` |
| `unit_price` | `float` | Wajib, angka `>= 0` | `75000.0` |
| `updated_at` | `string` | Otomatis (UTC ISO-8601) | `"2026-11-26T10:30:00Z"` |

## 5. Spesifikasi 4 Endpoint CRUD (`inventory-api`)
Selain endpoint `GET /health` (`200 OK`) untuk verifikasi konektivitas kontainer, layanan menyediakan empat endpoint CRUD utama:

| Operasi | Method & Path | Request Body / Param | Respons Sukses | Respons Error Utama |
| :--- | :--- | :--- | :--- | :--- |
| **Create** | `POST /items` | JSON (`item_id`, `name`, `category`, `quantity`, `unit_price`) | `201 Created` (mengembalikan objek item + `updated_at`) | `409 Conflict` (ID duplikat), `422` (validasi gagal) |
| **Read** | `GET /items/{item_id}` | Path param `item_id` | `200 OK` (detail item JSON) | `404 Not Found` (item tidak ditemukan) |
| **Update** | `PUT /items/{item_id}` | Path param `item_id` + JSON (`name`, `category`, `quantity`, `unit_price`) | `200 OK` (objek item terbarui) | `404 Not Found`, `422` (validasi gagal) |
| **Delete** | `DELETE /items/{item_id}` | Path param `item_id` | `200 OK` (pesan konfirmasi penghapusan) | `404 Not Found` |

## 6. Strategi Efisiensi Kredit & Reproduksibilitas
Seluruh konfigurasi build didefinisikan secara deklaratif di `Dockerfile` (berbasis `python:3.12-slim` agar ukuran image kecil dan cepat di-push ke ECR). Pengujian fungsional dilakukan secara lokal terlebih dahulu sebelum *deployment* ke AWS, dan sesi AWS Lab dihentikan (`End Lab`) segera setelah bukti konektivitas terverifikasi agar konsumsi kredit tetap minimal.