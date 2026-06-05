# ABOUT.md

## Why this role

Respaid is solving a problem that actually kills small businesses, the gap between a delivered service and a collected payment. What draws me in is that the hard part isn't the collections logic itself; it's finding the right person at the right company before any outreach can happen. That's an enrichment and data pipeline problem, and it's exactly the kind of system I want to build. I've shipped a platform used by thousands (aladia.io) and I want to work on infrastructure that has the same kind of real-world consequence, not just user engagement metrics.

## How you work with AI tools

I use Claude Code as a primary tool, for architecture discussion, first drafts of code, and flushing out edge cases I might not have thought of. The judgment call is knowing when to take the output and when to push back. In this challenge, for example, the model's first plan draft was over-specified, it had detailed scoring tables and ASCII diagrams. I stripped it back to prose because a plan should communicate reasoning, not a spec. I treat the model as a fast, capable collaborator that needs direction, not a vending machine.

## Last project

A college portal platform for an Italian education institution, backend services, event-driven communication, CI/CD, and cloud deployment, used by thousands of students and instructors.

- **One ambiguity I faced:** How our microservices should communicate as we scaled horizontally. Redis Pub/Sub worked in development but it wasn't clear how it would behave with multiple service instances competing for the same events.
- **One tradeoff I made:** Migrated from Redis Pub/Sub to Google Pub/Sub. Redis was simpler and lower latency, but it broadcasts to all subscribers, which caused duplicate event processing once we scaled out. Google Pub/Sub added infrastructure complexity but gave us a competing consumer model and reliable delivery guarantees.
- **One mistake I made:** Assuming the event architecture would behave the same in production as in development. After deployment, multiple instances were processing the same events and writing duplicate records. It reinforced how important it is to test distributed systems under production-like conditions before you scale.
- **One review comment that changed my mind:** A teammate challenged my assumption that application-level deduplication checks were enough. That pushed me to address the architecture itself rather than patch the symptom, and it's what ultimately led to the Google Pub/Sub migration.

## What I'd improve about this challenge

The two-stage gate works well as a forcing function, but the PLAN.template.md prompts lean toward quantity ("cover architecture, sources, quality, privacy, clarifying questions"). A note that a tight half-page plan beats a thorough three-pager would align the template with the rubric, which already says "3 sharp questions beat 15 shallow ones."
