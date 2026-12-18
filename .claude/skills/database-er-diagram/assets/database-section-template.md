### Database Design

#### Chosen Database

| Attribute                             | Requirement                   |
|---------------------------------------|-------------------------------|
| **ACID**                              | Yes                           |
| **CAP**                               | Consistency over Availability |
| **Structured / Unstructured**         | Structured                    |
| **Read Heavy / Write Heavy**          | Write Heavy                   |
| **High Availability**                 | Yes                           |
| **Multi-AZ support**                  | Required                      |
| **Read Replicas**                     | Required                      |
| **Automated backups**                 | Required                      |
| **Point in time recovery**            | Required                      |
| **Encryption at rest and in transit** | Required                      |
| **Multi-region disaster recovery**    | Required                      |

- <Why this database type fits the component's characteristics.>
- We can go with <engine, e.g. Amazon RDS for PostgreSQL> for the <Component Name> Component database.

#### Entity Relationship Diagram

```mermaid
erDiagram
    TABLE_A ||--o{ TABLE_B : "has"
    TABLE_A {
        UUID ID PK
        TIMESTAMPTZ CREATED_AT
        TIMESTAMPTZ UPDATED_AT
    }
    TABLE_B {
        UUID ID PK
        UUID TABLE_A_ID FK
    }
```

#### Database Schema

Note: `Size` is the maximum number of characters for `VARCHAR(n)`; `-` means a fixed-size or unbounded type (UUID, TIMESTAMPTZ, INTEGER, JSONB, TEXT).

##### **1. <TABLE_NAME>**

| Column     | Data Type   | Size | Constraint   | Description               |
|------------|-------------|------|--------------|---------------------------|
| ID         | UUID        | -    | PK, NOT NULL | Unique identifier         |
| CREATED_AT | TIMESTAMPTZ | -    | NOT NULL     | Record creation timestamp |
| UPDATED_AT | TIMESTAMPTZ | -    | NOT NULL     | Last updated timestamp    |

**Constraints**

| Constraint Name | Constraint Type | Definition         |
|-----------------|-----------------|--------------------|
| PK_<TABLE_NAME> | PRIMARY KEY     | `PRIMARY KEY (ID)` |

**Additional Indexes**

| Index Name | Definition | Purpose |
|------------|------------|---------|
|            |            |         |

**Views**

View required: **Yes / No**. <Why: e.g. a business rule or multi-table join reused by several APIs or jobs. If No, one line on why plain table queries suffice.>

<If Yes, list each view and give its creation statement:>

| View Name | Purpose |
|-----------|---------|
| V_<NAME>  |         |

```sql
CREATE VIEW V_<NAME> AS
SELECT ...;
```

