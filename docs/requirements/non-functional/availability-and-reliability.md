# Availability and Reliability

The following targets are proposed starting points. They should be validated against expected usage, infrastructure cost and product commitments.

| Category          | Requirement                                                                                                        |
|-------------------|--------------------------------------------------------------------------------------------------------------------|
| Availability      | The platform should target 99.9% monthly availability for production components.                                   |
| Reliability       | Transient failures should use bounded retries with exponential backoff and jitter where appropriate.               |
| Recovery          | Recovery Time Objective (RTO) and Recovery Point Objective (RPO) should be defined and tested.                     |
| Disaster Recovery | The platform should support backup, restore and disaster-recovery procedures.                                      |
| Data Integrity    | The platform should preserve consistency and integrity of conversations, knowledge, permissions and usage records. |
