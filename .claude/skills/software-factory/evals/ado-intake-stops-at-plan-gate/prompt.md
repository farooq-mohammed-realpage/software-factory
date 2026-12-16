---
tags: [skill-creator, software-factory]
max_turns: 60
timeout_seconds: 1800
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash, Agent]
---

run the factory on ADO 4521 (https://dev.azure.com/Realpage-Azure/Orders/_workitems/edit/4521). ADO connector isn't available in this session, the exported item is in work-item-4521.json at the repo root

Input files: work-item-4521.json, .factory/profile.md, Orders.sln, src/, tests/
