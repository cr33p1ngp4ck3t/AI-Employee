Draft and schedule social media posts across platforms (Facebook, Instagram, Twitter/X).

## Instructions

1. Read `vault/Business_Goals.md` for current objectives and messaging priorities
2. Read `vault/Company_Handbook.md` for social media rules and communication guidelines
3. Determine the platform and topic: $ARGUMENTS
   - If no platform specified, draft for all platforms (adapted per platform)
   - If no topic specified, choose based on current business goals

4. Draft platform-specific content:

### Facebook
- Longer form, conversational, can include links
- 1-3 paragraphs, engaging question or story
- Include a clear CTA

### Instagram
- Visual-first — describe the ideal image/graphic to pair with it
- Caption: hook + value + CTA, under 2200 chars
- 20-30 relevant hashtags (mix of popular + niche)
- Suggest posting time

### Twitter/X
- Under 280 characters per tweet
- Can draft a thread (numbered tweets) for longer content
- 1-3 hashtags max
- Punchy, direct tone

5. Write each draft to `vault/Pending_Approval/` as:

```markdown
---
type: social_media
platform: [facebook|instagram|twitter]
created: [timestamp]
status: pending_approval
topic: [brief topic]
---

## [Platform] Post Draft

[The actual post content]

## Image Suggestion (if applicable)
[Description of ideal visual]

## Metadata
- Character count: [count]
- Hashtags: [list]
- Best posting time: [suggestion]
- Target audience: [description]

## To Approve
Move this file to vault/Approved/ to schedule posting.
```

6. Update `vault/Dashboard.md` with pending social posts count

## Guidelines
- Maintain consistent brand voice across platforms
- Adapt tone per platform (professional on LinkedIn, casual on Twitter, visual on Instagram)
- No controversial, political, or offensive content
- All posts require human approval before publishing
- Reference real business milestones and achievements when possible
- Never use AI-generated disclaimers in the post content

## Output
Show all drafted posts and confirm they were saved to Pending_Approval.
