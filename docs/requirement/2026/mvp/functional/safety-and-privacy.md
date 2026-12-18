# Safety and Privacy

Functional requirements: FR-13, FR-16.

## FR-13: AI Safety and Content Governance

- The platform should apply safety checks to user inputs and AI-generated responses.
- The platform should support configurable content moderation policies.
- The platform should detect and handle potentially harmful or disallowed requests.
- The platform should protect against direct and indirect prompt injection.
- The platform should treat uploaded documents and external content as untrusted input.
- The platform should not allow retrieved content to override system instructions or authorization policies.
- The platform should enforce tool permissions independently of AI-generated instructions.
- The platform should provide appropriate handling for unsafe or unsupported requests.

---

## FR-16: Data Privacy and Lifecycle Management

- Users should be able to request export of their personal data.
- Users should be able to request deletion of their accounts and associated personal data.
- The platform should support configurable data-retention policies.
- The platform should support deletion of conversations, uploaded files, generated media and associated derived data according to the applicable deletion policy.
- The platform should define how deleted data is handled in indexes, caches, backups and external integrations.
- The platform should provide appropriate data-deletion status where deletion is asynchronous.
- The platform should support applicable privacy and regulatory requirements based on deployment geography and customer obligations.
