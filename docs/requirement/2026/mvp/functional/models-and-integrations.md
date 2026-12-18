# Models and Integrations

Functional requirements: FR-06, FR-07.

## FR-06: MCP, Agent and Skill Integration

- Users should be able to register and configure custom MCP servers, agents and skills, subject to their permissions and subscription entitlements.
- The platform should support discovering available tools from registered MCP servers.
- The platform should support enabling and disabling integrations.
- The platform should securely store integration credentials.
- The platform should support updating and revoking integration credentials.
- The platform should validate integration configurations before enabling them.
- Sensitive or irreversible actions should require user confirmation where applicable.
- The platform should prevent an integration from accessing resources beyond its explicitly granted permissions.

---

## FR-07: AI Model Management

- The platform should support multiple AI model providers.
- The platform should maintain a catalog of available AI models.
- Users should be able to view the models available to them.
- Users should be able to select an AI model for an assistant or conversation.
- Users should be able to configure a default model for an assistant.
- The platform should maintain model capabilities, such as text generation, image understanding, audio processing and image generation.
- The platform should validate model compatibility with requested input and output modalities.
- The platform should support model-specific configuration where applicable.
- The platform should support provider-level rate limits and usage restrictions.
- The platform should handle model unavailability and provider failures.
- The platform should track model usage and estimated cost.
- The platform should abstract provider-specific APIs behind a common model integration layer.
