# AI Orchestration Service

## API Guidelines

- Default Request Headers

| Header Name          | Required            | Comment                                              |
|----------------------|---------------------|------------------------------------------------------|
| **X-Correlation-Id** | false               | If not provided, generate one and use it for tracing |
| **Content-Type**     | true (for POST/PUT) | Must be `application/json` for JSON payloads         |
| **Accept**           | true                | Must be `application/json` for JSON payloads         |

- Default Response Headers

| Header Name          | Required | Comment                            |
|----------------------|----------|------------------------------------|
| **X-Correlation-Id** | true     | The correlationId used for tracing |
| **Content-Type**     | true     | Must be `application/json`         |

## API Design

### AOS-API-00 Health Check Endpoint

| Attribute                        | Value                             |
|----------------------------------|-----------------------------------|
| **Protocol**                     | REST                              |
| **Method**                       | GET                               |
| **Endpoint**                     | `/ai-orchestration/api/v1/health` |
| **Authentication**               | No                                |
| **Authorization**                | No                                |
| **Caching**                      | No                                |
| **Audit**                        | No                                |
| **Synchronous/Asynchronous**     | Synchronous                       |
| **Number of request per second** | 1                                 |
| **Idempotency**                  | Yes                               |
| **Pagination**                   | No                                |
| **Internal/External**            | External                          |
| **Read/Write Heavy**             | Read Heavy                        |


### POS-API-01 chat

| Attribute                              | Value                           |
|----------------------------------------|---------------------------------|
| **Protocol**                           | Websocket                       |
| **Method**                             | POST                            |
| **Endpoint**                           | `/ai-orchestration/api/v1/chat` |
| **Authentication**                     | Yes                             |
| **Authorization**                      | No                              |
| **Caching**                            | No                              |
| **Audit**                              | No                              |
| **Synchronous/Asynchronous/Streaming** | Streaming                       |
| **Number of request per second**       |                                 |
| **Idempotency**                        | No                              |
| **Pagination**                         | No                              |
| **Internal/External**                  | External                        |
| **Read/Write Heavy**                   | Write Heavy                     |

**Request Payload:**
```json
{
   "model" : {
      "name" : "<model_name>"
   },
   "conversation" : {
      "id" : "<conversation_id>",
      "text_input" : [ "<user_input>" ],
      "image_input" : [ "<image_input_blob_path>" ],
      "audio_input" : [ "<audio_input_blob_path>" ],
      "video_input" : [ "<video_input_blob_path>" ],
      "file_input" : [ "<file_input_blob_path>" ]
   }
}
```

**Response Payload:**
```json
{
   "conversation" : {
      "id" : "<conversation_id>",
      "text_input" : [ "<user_input>" ],
      "image_input" : [ "<image_input_blob_path>" ],
      "audio_input" : [ "<audio_input_blob_path>" ],
      "video_input" : [ "<video_input_blob_path>" ],
      "file_input" : [ "<file_input_blob_path>" ],
      "message" : {
         "id" : "<message_id>",
         "text_output" : [ "<text_output>" ],
         "image_output" : [ "<image_output_blob_path>" ],
         "audio_output" : [ "<audio_output_blob_path>" ],
         "video_output" : [ "<video_output_blob_path>" ],
         "file_output" : [ "<file_output_blob_path>" ]
      }
   }
}
```

1. User asks a question the AI Orchestration Service (AOS) via the chat endpoint.
2. AOS gets these details in parallel from different services with a timeout of 3 seconds for each service. If any service does not respond within 3 seconds, AOS will proceed without that information.
   2.1. AOS first asks for conversation history from Conversation Management Service (CMS) with timeout of 3 seconds. If CMS does not respond within 3 seconds, AOS will proceed without conversation history.
   2.2. AOS asks for the user memory from Memory Management Service (MMS) with timeout of 3 seconds. If MMS does not respond within 3 seconds, AOS will proceed without user memory.
   2.3. AOS asks for MCP, Agent and Skills from AI Integration Service (AIS) with timeout of 3 seconds. If AIS does not respond within 3 seconds, AOS will proceed without MCP, Agent and Skills.
   2.4. AOS asks for Knowledge base from Knowledge Management Service (KMS) with timeout of 3 seconds. If KMS does not respond within 3 seconds, AOS will proceed without knowledge base.
3. AOS Uses this information and provides it to the AI model gateway service to generate a response. 
4. Once the response is received from the AI model gateway service, AOS sends the response to response generation service to get the final response to the user.
5. AOS sends the final response to the user via the websocket connection.


### POS-API-02 List Available Models

| Attribute                              | Value                             |
|----------------------------------------|-----------------------------------|
| **Protocol**                           | REST                              |
| **Method**                             | POST                              |
| **Endpoint**                           | `/ai-orchestration/api/v1/models` |
| **Authentication**                     | Yes                               |
| **Authorization**                      | No                                |
| **Caching**                            | No                                |
| **Audit**                              | No                                |
| **Synchronous/Asynchronous/Streaming** | Synchronous                       |
| **Number of request per second**       |                                   |
| **Idempotency**                        | No                                |
| **Pagination**                         | No                                |
| **Internal/External**                  | External                          |
| **Read/Write Heavy**                   | Write Heavy                       |
