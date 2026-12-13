# Personal AI Assistant – High Level Architecture

**Application:** Personal AI Assistant (Natural AI for You)  
**Tagline:** Your AI. Your way.  
**Description:** Personal AI Assistant is a personalized AI assistant platform that enables individuals to create, configure, manage and interact with intelligent AI assistants.

## Table of Contents

- [Architecture Style](#architecture-style)
- [Layered Architecture](#layered-architecture)
- [High Level Architecture](#high-level-architecture)
- [Services](#services)
- [External Services](#external-services)
- [Tech Stack](#tech-stack)
- [Guidelines](#guidelines)

---

## Architecture Style

| Style                     | Reason                                                                                 |
|---------------------------|----------------------------------------------------------------------------------------|
| Microservice architecture | Independent services can be managed, scaled and deployed separately                    |
| API First approach        | Every capability is exposed as an API to enable coordination and future extensibility  |
| Event-Driven Architecture | Async operations (ingestion, media generation, notifications) decouple services        |

---

## Layered Architecture

**Architecture Diagram:** ![Layered Architecture](docs/Layered_HLAD.png)

---

## High Level Architecture

**Architecture Diagram:** ![High Level Architecture](docs/High_Level_Architecture_Diagram.png)

---

## Services

| Service               | Responsibility                                                                                          |
|-----------------------|---------------------------------------------------------------------------------------------------------|
| Identity Service      | User registration, login, logout, password reset, profile, account deletion and data export             |
| Notification Service  | Email and in-app notifications for account events and async operation status                            |
| Subscription Service  | Manage subscription plans opted by the user, payments etc                                               |
| Orchestration Service | Handle user queries, coordinate model calls, tool execution and response streaming                      |
| Usage Service         | Usage tracking and quota management                                                                     |
| Conversation Service  | Store and retrieve conversations, manage feedback, support export and retention policies                |
| Knowledge Service     | RAG pipeline — file and URL ingestion, chunking, indexing, retrieval and citations                      |
| Assistant Service     | Organization provisioning, member invitations, role assignment and deprovisioning, workspace management |
| Memory Service        | Store and manage permitted user preferences and contextual memory per workspace policy                  |
| Asset Service         | File and Media management                                                                               |
| Audit Service         | User activity and audit trails                                                                          |


---

## External Services

| Name                                        | Purpose                                                                                      |
|---------------------------------------------|----------------------------------------------------------------------------------------------|
| Identity and Authorization Management (IAM) | User authentication, SSO (SAML/OIDC) and session management                                  |
| Content Delivery Network (CDN)              | To cache UI pages for faster delivery and reduced latency                                    |
| API Gateway                                 | Rate limiting, authentication enforcement and traffic routing to downstream services         |
| Load Balancer                               | Traffic distribution across service instances                                                |
| Distributed Cache                           | Store frequently accessed data such as sessions, model catalog and assistant configuration   |
| SQL Database                                | ACID-guaranteed storage for users, conversations, assistants, permissions and audit records  |
| NoSQL Database                              | Unstructured or flexible-schema data such as messages and media metadata                     |
| Vector Database                             | Semantic search index for knowledge-base retrieval (RAG)                                     |
| Message Broker                              | Async processing for ingestion pipelines, notifications and tool execution events            |
| Blob Storage                                | Store uploaded files and generated images, audio and video                                   |
| Elasticsearch database                      | Full-text search across conversations and knowledge bases                                    |
| Kibana / Log Aggregation                    | Centralized application log storage and debugging                                            |
| Configuration Service                       | Externalized environment-specific application configuration                                  |
| Secret Service                              | Secure storage and rotation of API keys and integration credentials                          |
| AI Model Provider                           | Large Language Model provider                                                                |

---

## Tech Stack

| Technology | Usage                               |
|------------|-------------------------------------|
| Docker     | Container image creation            |
| Kubernetes | Container orchestration and scaling |
| Java 28+   | Backend services                    |
| ReactJS    | Frontend web application            |

---

## Guidelines

- **Distributed Tracing:** An `X-Correlation-Id` header must be propagated in all API requests and async messages (e.g. Kafka events) to enable end-to-end tracing and debugging.
- **Error Response Format:** All APIs must return errors in the following standard format:

```json
{
  "error": [
    {
      "code": "<error_code>",
      "service": "<service_name>",
      "correlationId": "<correlation_id>",
      "technical_error": [
        {
          "component": "<component_name>",
          "message": "<technical error message>"
        }
      ],
      "business_error": [
        {
          "component": "<component_name>",
          "message": "<business error message>"
        }
      ]
    }
  ]
}
```

- For device/session management, let's store the sessionId in the token it self.
- Define a retention period for each data that is stored in the system (file or conversations or memory etc).
