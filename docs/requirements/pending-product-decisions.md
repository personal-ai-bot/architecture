# Important Product Decisions Pending

The following decisions need to be finalized before the requirements can be considered architecture-ready.

| Area                    | Decision Required                                                                                                                               | Status                                                                                          |
|-------------------------|-------------------------------------------------------------------------------------------------------------------------------------------------|-------------------------------------------------------------------------------------------------|
| Workspace Model         | Every user receives a default workspace and can create multiple workspaces. The creator owns the workspace. Workspace sharing is not supported. | User gets a default workspace and can create multiple workspace in same personal account of org |
| AI Provider Credentials | Will Personal AI Assistant manage provider credentials centrally, support Bring Your Own Key (BYOK), or support both?                           | Provider credentials centrally                                                                  |
| Knowledge Access        | Should knowledge permissions be inherited from the workspace, or should individual documents support separate permissions?                      | Inherit from workspace                                                                          |
| Tool Execution          | Which operations require explicit user approval before execution?                                                                               | Payments, Before external file changes etc                                                      |
| Data Retention          | What are the retention periods for conversations, files, generated media, logs and backups?                                                     | 180 days                                                                                        |
| Deployment Geography    | Which regions and data-residency requirements must be supported?                                                                                | India                                                                                           |
| Scale                   | What are the expected MAU, DAU, concurrent sessions and peak AI request rates?                                                                  | MAU (Monthly active users = 1,00,000), DAU (Daily active Users = 10,000)                        |
