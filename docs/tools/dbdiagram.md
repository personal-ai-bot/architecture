# dbdiagram.io

## Overview

| **Attribute** | Value                                                                                                   |
|---------------|---------------------------------------------------------------------------------------------------------|
| **Used for**  | Entity relationship diagrams                                                                            |
| **Where**     | `er-diagram.txt` (DBML source) and the exported `er-diagram.svg` under `component-level-design/*/docs/` |
| **Language**  | [DBML](https://dbml.dbdiagram.io/docs/), the Database Markup Language                                   |
| **Link**      | [dbdiagram.io](https://dbdiagram.io/)                                                                   |

## How to use it

1. Paste `er-diagram.txt` into dbdiagram.io and edit the tables there.
2. Export as SVG and save it next to the source as `er-diagram.svg`.
3. Commit both files. The component page shows the SVG under **Entity Relationship Diagram**.

!!! note
    New component pages may use an inline Mermaid `erDiagram` instead, which needs no export step.

!!! tip "Live sample"
    The sample below embeds the real source file from the repo, so it always matches what the component pages use.

## Sample

Notification `EVENT` table (`component-level-design/notification-service/docs/er-diagram.txt`).

=== "Rendered"

    ![Notification ER diagram](../component-level-design/notification-service/docs/er-diagram.svg)

=== "Source (DBML)"

    ```text
    --8<-- "docs/component-level-design/notification-service/docs/er-diagram.txt"
    ```
