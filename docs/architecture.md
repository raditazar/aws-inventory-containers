# Architecture Diagram — Track B (Containers)

```mermaid
flowchart TB
    subgraph ClientLayer["External / Client & Developer"]
        User["Client / API Tester\n(curl / Browser / Postman)"]
        Dev["Developer / GitHub Repo\n(Source Code & Dockerfile)"]
    end

    subgraph AWS["AWS Cloud (Region: us-east-1)"]
        subgraph SecurityIAM["IAM & Security Controls"]
            IAM["IAM Lab Credentials / Role\n(Least-Privilege ECR Push/Pull & EC2 Auth)"]
            CW["Amazon CloudWatch\n(Planned: Container Logs & Metrics)"]
        end

        ECR["Amazon ECR (Private Registry)\nRepository: inventory-api\n[Built in Week 12]"]

        subgraph VPC["Amazon VPC (LabVPC)"]
            IGW["Internet Gateway"]
            subgraph PubSub["Public Subnet (PublicSubnet1)"]
                subgraph SG["Security Group (Inbound: TCP 8000, SSH 22 restricted)"]
                    subgraph EC2["Amazon EC2 Host (Amazon Linux + Docker Engine)"]
                        C1["Container 1: inventory-api\nPython FastAPI (Port 8000)\n[Built & Verified in Week 12]"]
                        C2["Container 2: stock-audit-service\nAudit & Low-Stock Worker\n[Planned - Next Iteration]"]
                    end
                end
            end
            subgraph PrivSub["Private Subnet (Planned Persistence)"]
                DB[("Amazon RDS MySQL\nInventory & Audit DB\n[Planned - Next Iteration]")]
            end
        end
    end

    %% Request / Data Flow
    User -- "1. HTTP Request (CRUD /health)\nTCP :8000" --> IGW
    IGW -- "2. Route via Public IP" --> C1
    C1 -. "3. Planned Event/Sync\n(Stock Changes)" .-> C2
    C1 -. "4. Planned SQL Read/Write\nTCP :3306" .-> DB
    C2 -. "5. Planned Audit Write\nTCP :3306" .-> DB

    %% Container Build & Pull Flow
    Dev -- "A. docker build & push\n(HTTPS + ECR Token)" --> ECR
    IAM -. "Authenticates\nget-login-password" .-> ECR
    ECR -- "B. docker pull inventory-api:latest\n(HTTPS)" --> EC2
    EC2 -. "Planned Log Stream" .-> CW