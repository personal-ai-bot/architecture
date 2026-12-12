# Coding Guidelines

1. Make sure to mark the variables and method arguments final unless they are meant to be mutable. This helps with thread safety and makes the code easier to reason about.
2. Make sure the DB Tables, Columns, Constrains, and Indexes are in UPPERCASE. This is a common convention in SQL and helps distinguish them from other identifiers.
3. Mark the repository interfaces with @Repository annotation. This helps Spring to recognize them as repositories and enables exception translation.
4. Add @Builder annotation on the entity and model classes. This provides a convenient way to create instances of these classes using the builder pattern, which can improve code readability and maintainability.
5. Make sure each model class has annotation of @Data from lombok. This is toString and HashCode implementation, so it would be better.   
