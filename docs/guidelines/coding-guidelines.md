# Coding Guidelines

## 1. General Coding Principles

- Follow clean code principles and SOLID design principles.
- Prefer simple, readable and maintainable code over unnecessary abstraction.
- Follow the DRY (Don't Repeat Yourself) principle without introducing premature abstractions.
- Follow the principle of least privilege.
- Avoid hardcoded values, credentials, secrets and environment-specific configurations.
- Use meaningful names for classes, methods, variables and constants.
- Keep methods focused on a single responsibility.
- Avoid deeply nested conditions and unnecessarily complex logic.
- Remove unused code, imports, dependencies and commented-out code.
- Avoid premature optimization.

## 2. Naming Conventions

- Use descriptive names that clearly communicate intent.
- Follow the standard naming conventions of the programming language.
- Use consistent naming conventions across all components.
- Avoid abbreviations unless they are commonly understood.
- Constants should use the language's recommended constant naming convention.
- Boolean variables and methods should use meaningful prefixes such as `is`, `has`, `can` or `should`.

## 3. Code Structure and Organization

- Organize code by business domain or feature where appropriate.
- Maintain clear separation of concerns between layers.
- Keep business logic independent of infrastructure and framework-specific implementations wherever practical.
- Avoid tight coupling between modules and components.
- Define clear interfaces at appropriate integration boundaries.
- Avoid circular dependencies.
- Keep classes and methods small and focused.
- Prefer composition over inheritance where appropriate.

## 4. Error and Exception Handling

- Handle exceptions explicitly and at the appropriate application boundary.
- Do not silently swallow exceptions.
- Avoid using exceptions for normal business control flow.
- Define meaningful custom exceptions for business-specific scenarios.
- Use centralized exception handling where supported by the framework.
- Return standardized error responses through API boundaries.
- Preserve the original exception as the cause when wrapping exceptions.
- Do not expose stack traces, internal implementation details or sensitive information to API consumers.
- Log exceptions with sufficient context for troubleshooting.

## 5. Logging Guidelines

- Use structured logging wherever possible.
- Use appropriate log levels:
    - `ERROR`: Unexpected failures requiring attention.
    - `WARN`: Recoverable problems or unexpected situations.
    - `INFO`: Important business or application lifecycle events.
    - `DEBUG`: Detailed diagnostic information.
    - `TRACE`: Fine-grained execution details.
- Include correlation IDs and relevant business identifiers in logs.
- Avoid logging passwords, access tokens, refresh tokens, OTPs, secrets and sensitive personal information.
- Avoid excessive logging inside loops and frequently executed code paths.
- Do not log the same exception repeatedly across multiple layers without adding value.

## 6. Configuration Management

- Externalize environment-specific configuration.
- Maintain separate configuration profiles for local, development, testing, staging and production environments where required.
- Never store credentials or secrets in source control.
- Retrieve secrets from an approved secret management solution.
- Validate mandatory configurations during application startup.
- Use sensible defaults only where safe.
- Avoid scattering configuration values throughout the codebase.

## 7. Security Guidelines

- Validate all external inputs.
- Apply authentication and authorization checks at appropriate boundaries.
- Follow secure coding practices and OWASP recommendations.
- Use parameterized queries or ORM mechanisms to prevent SQL injection.
- Encode output appropriately to prevent injection vulnerabilities.
- Avoid insecure deserialization.
- Encrypt sensitive data in transit and at rest where required.
- Apply least-privilege access to databases, components and infrastructure.
- Keep dependencies and frameworks updated with security patches.
- Never commit secrets, private keys or credentials to source control.

## 8. Database and Transaction Management

- Use database transactions to maintain consistency across related database operations.
- Keep transactions as short as possible.
- Avoid making external network calls while holding database transactions open.
- Use database constraints to enforce data integrity.
- Avoid unnecessary database queries and N+1 query problems.
- Use pagination or batch processing for large datasets.
- Define appropriate indexes based on query patterns.
- Use optimistic or pessimistic locking where concurrency requires it.
- Ensure database operations are safe to retry where applicable.
- Avoid exposing persistence entities directly through API contracts.

## 9. API and Integration Guidelines

- Follow the organization's API Guidelines.
- Define clear request and response contracts.
- Validate incoming requests.
- Set appropriate connection and read timeouts for external calls.
- Define retry policies for transient failures.
- Use circuit breakers where appropriate for unreliable downstream dependencies.
- Ensure retryable operations are idempotent.
- Avoid synchronous component-to-component calls when asynchronous communication is more appropriate.
- Propagate correlation and tracing context across component boundaries.
- Avoid exposing internal implementation details through public API contracts.

## 10. Concurrency and Asynchronous Processing

- Ensure thread safety when sharing mutable state.
- Avoid blocking operations in asynchronous execution paths.
- Define bounded thread pools and queues.
- Handle task failures explicitly.
- Ensure asynchronous consumers are idempotent.
- Define retry and dead-letter handling for message processing.
- Avoid creating unmanaged threads.
- Define concurrency limits based on available resources.

## 11. Testing Guidelines

- Write unit tests for business logic.
- Write integration tests for database, messaging and external system interactions.
- Write API tests for request validation, response contracts and error scenarios.
- Include positive, negative and boundary test cases.
- Test failure scenarios and retry behavior.
- Avoid depending on execution order between tests.
- Use mocks only where appropriate; do not mock every dependency.
- Ensure tests are repeatable and isolated.
- Maintain meaningful test coverage without treating coverage percentage as the only quality measure.

## 12. Code Quality and Static Analysis

- Use automated formatting and linting tools.
- Integrate static code analysis into the development pipeline.
- Identify and fix critical code smells and security vulnerabilities.
- Avoid suppressing static analysis warnings without justification.
- Define minimum quality gates for pull requests.
- Keep dependencies up to date and remove unused dependencies.

## 13. Documentation

- Document complex business logic and non-obvious implementation decisions.
- Document public interfaces and integration contracts.
- Add comments explaining why something is done, rather than repeating what the code already expresses.
- Maintain architecture decision records (ADRs) for significant technical decisions.
- Keep documentation synchronized with implementation changes.

## 14. Git and Code Review Guidelines

- Use meaningful and descriptive commit messages.
- Keep commits focused on logical changes.
- Do not commit generated files, build artifacts, secrets or local configuration.
- Use feature branches and pull requests.
- Require code reviews before merging changes into protected branches.
- Ensure automated tests and quality checks pass before merging.
- Review security, maintainability, performance and backward compatibility during code reviews.
- Avoid unrelated changes in a single pull request.

## 15. Performance and Resource Management

- Avoid unnecessary object creation and expensive computations.
- Use connection pooling for database and external connections.
- Configure appropriate connection, read and execution timeouts.
- Avoid loading large datasets entirely into memory.
- Close resources appropriately or use automatic resource management.
- Monitor application memory, CPU, thread usage and connection pools.
- Optimize based on measurements and profiling rather than assumptions.

---

# Java and Spring Boot Specific Guidelines

## 16. Java Coding Standards

- Follow standard Java naming conventions.
- Use appropriate access modifiers; avoid public visibility unless required.
- Prefer immutable objects where practical.
- Use `final` for variables and fields that should not be reassigned.
- Use Java records for suitable immutable data carriers.
- Use `Optional` primarily for return values where absence is meaningful; avoid using it indiscriminately in fields and method parameters.
- Use try-with-resources for resource management.
- Avoid unnecessary use of static methods and global state.
- Prefer the Java standard library over custom implementations when appropriate.

## 17. Spring Boot Standards

- Use constructor injection instead of field injection.
- Use `@ConfigurationProperties` for grouped and type-safe configuration.
- Use Bean Validation for request validation.
- Use `@RestControllerAdvice` for centralized exception handling.
- Keep controllers thin; business logic should reside in component/domain components.
- Use Spring Data repositories for persistence operations where appropriate.
- Define transaction boundaries explicitly using `@Transactional`.
- Avoid putting business logic inside controllers, repositories or entity lifecycle callbacks.
- Use Spring Security for authentication and authorization integration.
- Use Spring Boot Actuator for health checks and application metrics.
- Externalize environment-specific configuration using profiles and configuration management.

## 18. Build and Dependency Management

- Use Maven or Gradle consistently across the project.
- Prefer dependency versions managed through a BOM or centralized dependency management.
- Avoid unnecessary dependencies.
- Review dependency licenses and known vulnerabilities.
- Ensure builds are reproducible.
- Separate test dependencies from production dependencies.

## 19. Mandatory Development Quality Checks

Before submitting code for review, ensure:

- Code follows the agreed coding conventions.
- No secrets or credentials are committed.
- Unit and integration tests pass.
- No critical static analysis or security issues remain.
- Exceptions are handled appropriately.
- Logs do not contain sensitive information.
- API and integration contracts are updated if changed.
- Database migrations are included if required.
- Configuration changes are documented.
- Relevant technical documentation is updated.
