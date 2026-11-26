# NAFU – High Level Architecture

**Application:** NAFU (Natural AI for You)  
**Tagline:** Your AI. Your way.  
**Description:** NAFU is a personalized AI assistant platform that enables individuals and organizations to create, configure, manage and interact with intelligent AI assistants.

## Table of Contents

- [Architecture Style](#architecture-style)
- [Services](#services)
- [External Services](#external-services)
- [Tech Stack](#tech-stack)
- [Guidelines](#guidelines)

---

**Architecture Diagram:** https://app.eraser.io/workspace/gwO7bLXXGTMgMmZGNdXs


![High Level Architecture](./docs/layered_high_level_architecture_diagram.png)

---

## Architecture Style

| Style                     | Reason                                                                                 |
|---------------------------|----------------------------------------------------------------------------------------|
| Microservice architecture | Independent services can be managed, scaled and deployed separately                    |
| API First approach        | Every capability is exposed as an API to enable coordination and future extensibility  |
| Event-Driven Architecture | Async operations (ingestion, media generation, notifications) decouple services        |

---

## Services

| Service                                       | Responsibility                                                                                          |
|-----------------------------------------------|---------------------------------------------------------------------------------------------------------|
| User Management Service                       | User registration, login, logout, password reset, profile, account deletion and data export             |
| Notification Management Service               | Email and in-app notifications for account events and async operation status                            |
| Subscription & Entitlement Service            | Manage subscription plans opted by the user, payments etc                                               |
| AI Orchestrator Service                       | Handle user queries, coordinate model calls, tool execution and response streaming                      |
| AI Model gateway Service                      | Responsible for managing AI model integrations and exposing a common API to the orchestrator service    |
| Metering Service                              | Enforce subscription-based quotas, usage limits and abuse-prevention controls                           |
| Response Formatting and Presentation Service  | Generate and render responses across supported modalities (text, image, audio, video)                   |
| Conversation Management Service               | Store and retrieve conversations, manage feedback, support export and retention policies                |
| Knowledge Management Service                  | RAG pipeline — file and URL ingestion, chunking, indexing, retrieval and citations                      |
| AI Integration Service                        | Manage MCP server registrations, agents, skills, credentials and tool execution                         |
| Organization and Workspace Management Service | Organization provisioning, member invitations, role assignment and deprovisioning, workspace management |
| Memory Management Service                     | Store and manage permitted user preferences and contextual memory per workspace policy                  |
| AI Assistant Management Service               | Create, configure, publish, share and delete AI assistants                                              |
| AI Guardrail Service                          | Ensure AI assistants operate within defined ethical and safety guidelines                               |
| Audit Service                                 | Capture user actions and system events for auditing purposes                                            |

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
| Distributed Messaging Service               | Async processing for ingestion pipelines, notifications and tool execution events            |
| Blob Storage                                | Store uploaded files and generated images, audio and video                                   |
| Elasticsearch database                      | Full-text search across conversations and knowledge bases                                    |
| Kibana / Log Aggregation                    | Centralized application log storage and debugging                                            |
| Configuration Management Service            | Externalized environment-specific application configuration                                  |
| Secret Management Service                   | Secure storage and rotation of API keys and integration credentials                          |
| LLM Provider                                | Large Language Model provider                                                                |

---

## Tech Stack

| Technology | Usage                               |
|------------|-------------------------------------|
| Docker     | Container image creation            |
| Kubernetes | Container orchestration and scaling |
| Java 28+   | Backend services                    |
| Python     | ML/AI pipeline and backend services |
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
