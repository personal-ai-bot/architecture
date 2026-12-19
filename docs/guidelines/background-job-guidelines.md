# Scheduled Background Job Guidelines

- The following table provides a template for documenting the key attributes of a scheduled background job:

| Attribute                     | Value                                                                                                                                 |
|-------------------------------|---------------------------------------------------------------------------------------------------------------------------------------|
| **Job Name**                  | Unique name of the scheduled job                                                                                                      |
| **Purpose**                   | What the job is responsible for                                                                                                       |
| **Description**               | Exact selection criteria / processing logic (e.g. query, batch)                                                                       |
| **Interval / Schedule**       | Daily / Hourly / Every 5 minutes / Cron expression                                                                                    |
| **Timezone**                  | UTC (unless explicitly required otherwise)                                                                                            |
| **Leader election required**  | Yes / No                                                                                                                              |
| **Execution Mode**            | Single instance / Multiple instances / Distributed                                                                                    |
| **Distributed Lock Required** | Yes / No                                                                                                                              |
| **Execution Timeout**         | Maximum allowed execution duration                                                                                                    |
| **Retry Policy**              | Number of retries and retry interval                                                                                                  |
| **Failure Handling**          | Retry / Skip / Dead Letter Queue / Manual intervention                                                                                |
| **Idempotency**               | Yes / No                                                                                                                              |
| **Batch Size**                | Number of records processed per execution                                                                                             |
| **Concurrency**               | Sequential / Parallel                                                                                                                 |
| **Monitoring and Alerting**   | Success/failure metrics, execution duration and alerts                                                                                |
| **Audit**                     | Yes (publish an audit event to the [Audit Details topic](../component-level-design/audit-service/readme.md#audit-details-topic)) / No |

- Scheduled jobs must be designed to handle application restarts and unexpected failures.

- Jobs must be idempotent wherever possible to prevent duplicate processing.

- Define execution timeout and retry policies for every job.

- Ensure that concurrent executions do not process the same records unintentionally.

- Use leader election or distributed locking when a job must execute on only one application instance.

- Jobs processing large datasets should use pagination or batch processing.

- Log job start time, completion time, execution status, processed record count and failure details.

- Expose job execution metrics for monitoring and alerting.

- Define how missed executions are handled after application downtime.

- Avoid hardcoding schedules; make them configurable through application configuration.
