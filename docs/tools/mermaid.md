# Mermaid

## Overview

| **Attribute**   | Value                                                                                                        |
|-----------------|--------------------------------------------------------------------------------------------------------------|
| **Used for**    | Sequence diagrams (and any flow, state or ER diagram written as text)                                        |
| **Where**       | Inline ```` ```mermaid ```` blocks in component pages; `.mmd` sources under `component-level-design/*/docs/` |
| **Rendered by** | Material for MkDocs on this site, and natively by GitHub in the Markdown view                                |
| **Editor**      | [Mermaid live editor](https://mermaid.live/), or any text editor                                             |
| **Link**        | [mermaid.ai](https://mermaid.ai/)                                                                            |

## How to use it

1. Write the diagram inside a ```` ```mermaid ```` fenced block in the page. The site renders it and follows light/dark mode.
2. Participants use the service names (`Identity Service`, `IAM Service`). The numbered steps under the diagram use component wording.
3. Keep `autonumber` on, so each arrow matches a numbered step in the narrative below the diagram.

!!! tip "Live sample"
    The sample below embeds the real source file from the repo, so it always matches what the component pages use.

## Sample

Email notification flow (`component-level-design/notification-service/docs/email-notification.mmd`).

=== "Rendered"

    ```mermaid
    --8<-- "docs/component-level-design/notification-service/docs/email-notification.mmd"
    ```

=== "Source"

    ```text
    --8<-- "docs/component-level-design/notification-service/docs/email-notification.mmd"
    ```
