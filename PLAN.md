# Contact Finder

## Architecture

A three-phase CLI pipeline: fetch raw provider responses per company, resolve and cross-reference them into a single candidate contact, score it, then emit the result. The fetcher is the only I/O layer, everything downstream is a pure function over the raw responses. Output is a CSV or JSON file with one row per input company.

## Sources & strategy

Three source types, each independently fallible. A business registry is the most authoritative for identity but is often missing for small businesses and rarely includes contact info. A web/maps listing may return a phone and sometimes a name, but rarely a role, useful for corroboration, not as a standalone. An email/phone enrichment provider is most likely to return a reachable address but its self-reported confidence is unreliable without corroboration.

Sources are treated as votes. A contact that appears consistently across all three is far more trustworthy than one from enrichment alone.

## Quality

Confidence is built from how many independent sources agree. Registry establishes identity, listing adds corroboration, enrichment adds reachability. The more sources that independently point to the same person, the higher the score. Provider-reported confidence is not the same as verified confidence, a lone enrichment result scores low regardless.

Penalties apply when sources conflict: different surnames between providers, or a role absent from every source, represent uncertainty that must reduce confidence.

Registry alone should never clear the threshold, it gives identity but no way to reach the person. Enrichment alone should rarely clear it unless confidence is high and the address is domain-specific, not generic.

Common name aliases and initials are treated as matches. Surname conflicts reduce confidence rather than being silently resolved. Every emitted value traces back to at least one `source_url`. If no provider returns data, the row comes back empty with `needs_human_review = true`.

## Privacy / compliance

Will do: business contact info only, provenance on every emitted value, suppression/opt-out list support, full audit log of all lookups.

Will not do: personal or home data lookups, infer identity from protected characteristics, scrape sites that disallow it, treat a generic `info@` as a verified decision-maker, store raw responses beyond the processing run.

## Clarifying questions

**1. What is the target contact role hierarchy?**
- Why it matters: "decision-maker" means different things for a 3-person shop versus a 50-person logistics arm. The role hierarchy determines how I weight registry entries and whether roles like "Registered Agent" count.
- Default assumption: owner/founder is the primary target, office manager is the fallback.
- What changes: if AP manager is the priority, I'd add AP-specific lookups and penalize "Registered Agent" more heavily.

**2. What confidence threshold triggers human review?**
- Why it matters: this sets the precision/recall trade-off and determines how I calibrate the scoring model.
- Default assumption: 70. Rows below get `needs_human_review = true` and an empty contact, no partial data emitted.
- What changes: a lower threshold means emitting partial contacts under uncertainty; a higher one means registry-only rows always go to human review.

**3. Is this a one-time batch or an ongoing pipeline?**
- Why it matters: a one-time batch tolerates sequential processing and file-based I/O. An ongoing pipeline needs a queue, idempotency, and re-enrichment for stale records.
- Default assumption: one-time batch, a CLI script that reads the CSV and writes a results file.
- What changes: if ongoing, I'd switch to a job-based service with per-company jobs and a results store with `enriched_at` timestamps.
