---
description: Start or resume phases 5-8 (implementation, code review, verify, PR) for a planned story
agent: delivery-orchestrator
---
Run the delivery pipeline for story `${input:storyId:Story ID that finished planning}`.

Verify that planning is approved, then resume from the checkpoint. One phase at a time, human approval after each; approve per task during implementation unless I say otherwise.
