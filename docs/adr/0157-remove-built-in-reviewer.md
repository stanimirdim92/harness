# Remove the built-in code review trial

The owner ended the extra reviewer trial from ADR 0142. The harness uses its
reviewer personas for independent review. Claude Code disables its bundled
`code-review` skill through `skillOverrides`. Existing review records retain
their original finding IDs and release dispositions.
