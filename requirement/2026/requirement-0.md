# NAFU

- Application Name: NAFU (Natural AI for You)
- Application Tag line: Your AI. Your way.
- Application Description: NAFU is a cutting-edge Enterprise AI application designed to provide personalized AI assistant experiences. 

## Introduction

- NAFU is an Enterprise AI assistant application that leverages AI technology to provide users with a personalized and interactive experience. 
- The application should not only answer user queries but also learn from user interactions to improve its responses over time.

## Functional Requirements

### FR-01: User Registration, Login and Logout

- Users should be able to register with email and password. Email verification should be required for account activation.
- Users should be able to login securely using their registered email and password.
- Users should be able to logout from their account securely.
- Users should be able to reset their password in case they forget it, through a secure password reset process.
- Users should be able to delete the account and export their data to comply with data privacy regulations.
- Users should be able to register/login via social login options (Google, Facebook, LinkedIn, etc.) in the future.
- Tier / Plan should be bound to the user account and should be used to control the access to the features of the application. (Free, Go, Plus, Pro)

### FR-02: AI Assistant Interaction

- Users should be able to ask questions to the AI assistant and receive responses in various formats (Text, Image, Audio, Video).
  - Text input and Text output
  - Text input and Image output (Limit on image size and securely sharing the image with the user, option to view, delete and download the image)
  - Text input and Audio output (Limit on audio size and securely sharing the audio with the user, option to view, delete and download the audio)
  - Text input and Video output (Limit on video size and securely sharing the video with the user, option to view, delete and download the video)
  
  - Voice input and Text output
  - Voice input and Image output (Limit on image size and securely sharing the image with the user, option to view, delete and download the image)
  - Voice input and Audio output (Limit on audio size and securely sharing the audio with the user, option to view, delete and download the audio)
  - Voice input and Video output (Limit on video size and securely sharing the video with the user, option to view, delete and download the video)
  
  - Image input and Text output
  - Image input and Image output (Limit on image size and securely sharing the image with the user, option to view, delete and download the image)
  - Image input and Audio output (Limit on audio size and securely sharing the audio with the user, option to view, delete and download the audio)
  - Image input and Video output (Limit on video size and securely sharing the video with the user, option to view, delete and download the video)

  - Video input and Text output
  - Video input and Image output (Limit on image size and securely sharing the image with the user, option to view, delete and download the image)
  - Video input and Audio output (Limit on audio size and securely sharing the audio with the user, option to view, delete and download the audio)
  - Video input and Video output (Limit on video size and securely sharing the video with the user, option to view, delete and download the video)

- Streaming responses from the AI assistant should be supported instead of waiting for the complete response.

- Users should be able to upload the file to the AI assistant and ask questions about the file. The AI assistant should be able to read and understand the content of the file and provide relevant responses.

### FR-03: Conversation Management

- Users should be able to create a new conversation with the AI assistant.
- Users should be able to rename an existing conversation with the AI assistant.
- Users should be able to delete an existing conversation with the AI assistant with retention policy.
- Users should be able to search for a conversation by its history with the AI assistant.
- Users should be able to provide feedback on the AI assistant's responses to improve its performance.
  - Thumps Up and Down feedback for each response from the AI assistant.
  - Optional written feedback for each response from the AI assistant.
  - Use feedback for evaluation and improvement of the AI assistant's performance.
- Users should be able to export the conversation history with the AI assistant for future reference.

### FR-04: Render Text, Audio, Image and Video Responses

- Multimodel interaction and response generation should be supported by the AI assistant.

### FR-05: Feed the knowledge into the AI assistant

- At an enterprise level, organization should be able to feed the knowledge into the AI assistant to improve its responses.
  - Add/Remove knowledge through file upload (PDF, DOCX, TXT, CSV, etc.)
  - Add/Remove knowledge through URLs
  - Search the knowledge base
  - Control who can access the knowledge base and what knowledge they can access.
  - Display the source reference in the response from the AI assistant. 
  - Handle document versioning and updates to ensure the AI assistant has access to the most recent information.

### FR-06: Integrate custom MCP, Agents and Skills with the assistant to enhance its capabilities.

- Register and configure custom MCP, Agents and Skills with the AI assistant to enhance its capabilities.
- Manage integration credentials securely.

### FR-07: Select the AI model to be used for the assistant (e.g., GPT-3, GPT-4, etc.).

- Display the list of available AI models to the user and allow them to select the desired model for their assistant.
- Configure the default model.
- Support multiple model providers and allow users to select the AI model to be used for the assistant.


### FR-08: Customize the AI assistant's behavior and personality.

- Allow users to customize the AI assistant's behavior and personality to suit their preferences.
  - Assistant name and description
  - Personality and communication style. 
  - System instructions. 
  - Preferred language.

- Users should be able to copy the response from the AI assistant to the clipboard.

### FR-09: Onboarding and offboarding of the Organization and its users.

- Allow organizations to onboard and offboard their users to the AI assistant application.


## Non-Functional Requirements

| ID     | Category           | What we need to specify                                                                                 | 
|--------|--------------------|---------------------------------------------------------------------------------------------------------|
| NFR-01 | Availability       | 99.9% monthly availability for the MVP                                                                  |
| NFR-02 | API latency        | 95% of non-AI API requests complete within 300 ms                                                       |
| NFR-03 | Chat latency       | First streamed response token within 3 seconds at p95, excluding documented provider/network exceptions |
| NFR-04 | Scalability        | Support a defined peak of 1,000 concurrent active chat sessions initially                               |
| NFR-05 | Reliability        | Transient failures use bounded retries with exponential backoff                                         |
| NFR-06 | Security           | Encrypt data in transit and at rest                                                                     |
| NFR-07 | Authentication     | All protected APIs require authenticated identity                                                       |
| NFR-08 | Isolation          | No user or tenant can access another tenant's data without explicit authorization                       |
| NFR-09 | Recovery           | Define and test RTO (Recovery Time Objective) and RPO (Recovery Point Objective)                        |
| NFR-10 | Observability      | Correlate a user request across API, orchestration, model and tool execution                            |
| NFR-11 | Cost               | Track model usage and estimated cost per tenant and user                                                |


## Security Requirements

| ID      | Security requirement                                            |
|---------|-----------------------------------------------------------------|
| SEC-01  | Secure user authentication and session management               |
| SEC-02  | Role-based and resource-level authorization                     |
| SEC-03  | Strict user and tenant data isolation                           |
| SEC-04  | Encryption in transit and at rest                               |
| SEC-05  | Secure storage and rotation of API keys and integration secrets |
| SEC-06  | Protection against prompt injection and malicious documents     |
| SEC-07  | Authorization checks before MCP tool execution                  |
| SEC-08  | User confirmation for sensitive or irreversible actions         |
| SEC-09  | Audit logging for security-sensitive operations                 |
| SEC-10  | Rate limiting and abuse protection                              |
| SEC-11  | Secure file upload and malware/content scanning                 |
| SEC-12  | Data retention, export and deletion controls                    |
