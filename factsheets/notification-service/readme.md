# Notification Service


## Table of Contents

- [Introduction](#introduction)
- [Requirements](#requirements)
    - [Functional Requirements](#functional-requirements)
    - [Non-Functional Requirements](#non-functional-requirements)
- [Responsibility and boundary definition](#responsibility-and-boundary-definition)
- [Technology and architecture decisions](#technology-and-architecture-decisions)
- [Detailed Design](#detailed-design)
    - [Database Design](#database-design)
        - [Chosen Database](#chosen-database)
        - [Entity Relationship Diagram](#entity-relationship-diagram)
        - [Database Schema](#database-schema)
    - [API Specifications](#api-specifications)
    - [Scheduled Jobs](#scheduled-jobs)
    - [Sequence Diagrams](#sequence-diagrams)
- [Dependencies](#dependencies)
    - [Application Services](#application-services)
    - [Infrastructure Service](#infrastructure-service)

---

## Introduction

---

## Requirements

### Functional Requirements

| ID | Description |
|----|-------------|
| 01 |             |


### Non-Functional Requirements

| ID | Category | Description |
|----|----------|-------------|
| 01 |          |             |

---

## Responsibility and boundary definition

| Responsibility | Identity Service | Identity and Access Management |
|----------------|------------------|--------------------------------|
|                |                  |                                |

---

## Technology and architecture decisions

### Technology Decisions

| SI No | Decision Area                  | Decision Taken      |
|-------|--------------------------------|---------------------|
| 01    | Backend framework              | Java, Spring Boot   |
| 02    | Database                       | AWS RDS             |
| 03    | Cache                          | Redis               |
| 04    | Secret Management              | AWS Secrets Manager |
| 05    | Configuration Management       | AWS Parameter Store |
| 06    | Messaging Service              | AWS SNS / Kafka     |

### Architecture Decisions

| SI No | Decision Area                     | Decision Taken                             |
|-------|-----------------------------------|--------------------------------------------|
| 01    | Service architecture              | Microservices                              |
| 02    | API communication                 | REST APIs (Synchronous and Asynchronous)   |

### Notification Service Decisions

| SI No | Decision Area | Decision Taken |
|-------|---------------|----------------|
| 01    |               |                |

---

## Detailed Design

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


#### Entity Relationship Diagram

#### Database Schema

##### **1. <> Table**
| Column | Data Type | Size | Constraint | Description |
|--------|-----------|------|------------|-------------|
|        |           |      |            |             |

**Constraints**

| Constraint Name | Constraint Type | Definition |
|-----------------|-----------------|------------|
|                 |                 |            |

**Additional Indexes**

| Index Name | Definition | Purpose |
|------------|------------|---------|
|            |            |         |

### API Specifications

#### Health Check Endpoint API

| Attribute                        | Value                                  | 
|----------------------------------|----------------------------------------|
| **Method**                       | GET                                    |  
| **Endpoint**                     | `/internal/notification/api/v1/health` |
| **Authentication**               | No                                     |
| **Authorization**                | No                                     |
| **Caching**                      | No                                     |
| **Audit**                        | No                                     |
| **Synchronous/Asynchronous**     | Synchronous                            |
| **Number of request per second** | 1                                      |
| **Idempotency**                  | Yes                                    |
| **Pagination**                   | No                                     |
| **Internal/External**            | Internal                               |
| **Read/Write Heavy**             | NA                                     |

**Request Payload**: None

**Response Payload**:

```json
{
  "status": "UP"
}
```

### Scheduled Jobs

#### NS-BG-01 <>

| Attribute                    | Value | 
|------------------------------|-------|
| **Description**              |       |  
| **Interval**                 |       |
| **Leader election required** |       |

### Sequence Diagrams

---

## Dependencies

### Application Services

| Attribute | Description |
|-----------|-------------|
|           |             |

### Infrastructure Service

| Attribute                              | Description                              |
|----------------------------------------|------------------------------------------|
| Secret Service                         | For central secret management            |
| Configuration Service                  | For central configuration management     |
| SQL Database                           | For storing user and device data         |
| Email Service                          | For sending email notifications          |
