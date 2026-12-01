Draft a LinkedIn post to generate business visibility and sales.

## Instructions

1. Read `vault/Business_Goals.md` to understand current objectives, active projects, and target audience
2. Read `vault/Company_Handbook.md` for communication rules and social media guidelines
3. Analyze the topic: $ARGUMENTS (if no topic given, choose based on current business goals)

4. Draft a professional LinkedIn post following this structure:
   - **Hook**: Strong opening line that stops the scroll (question, bold claim, or story start)
   - **Value**: 3-5 lines of useful insight, lesson learned, or industry perspective
   - **CTA**: Soft call-to-action (ask a question, invite comments, share a link)
   - Keep it under 1300 characters (LinkedIn sweet spot)
   - Use line breaks for readability
   - Include 3-5 relevant hashtags at the end

5. Write the draft to `vault/Pending_Approval/` as:

```markdown
---
type: social_media
platform: linkedin
created: [timestamp]
status: pending_approval
topic: [brief topic]
---

## LinkedIn Post Draft

[The actual post content here]

## Metadata
- Character count: [count]
- Hashtags: [list]
- Best posting time: [suggestion based on day of week]

## To Approve
Move this file to vault/Approved/ to schedule posting.

## To Reject
Move this file to vault/Rejected/ with notes on what to change.
```

6. Update `vault/Dashboard.md` to note the pending post

## Guidelines
- Professional but authentic tone
- Focus on value, not self-promotion
- Reference real business experiences when possible
- No controversial or political content
- No AI-generated disclaimers in the post itself

## Output
Show the drafted post and confirm it was saved to Pending_Approval.
