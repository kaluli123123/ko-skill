# Evidence Plan for Logs, Data, and Unavailable Sources

Read this in Stage 5 before proposing a log, trace, or database probe, or when a source you need is unavailable.

- **Logs/traces:** discover configured sinks, paths, event names, and available correlation fields first. Filter by the incident time window and known request/session identifier, retaining relevant lines around the failure. Do not invent a log path or treat missing logging as proof that an operation never ran.
- **Data/SQL:** apply only when persistence or data consistency is on the causal path. Inspect the actual schema, dialect, and access constraints before writing queries; use known identifiers and parameters, explicit columns, and bounded time/key ranges and row limits. Check expected invariants or compare relevant records, not arbitrary table samples. Prefer a local snapshot or approved read-only connection; even a read-only production query needs authorization and a bounded cost. No writes, locking reads, mutating functions, or expensive query-plan execution as diagnostic shortcuts.
- **Unknown sources:** when logs, schema, or access are unavailable, state exactly what is missing and provide a discovery/capture step. Label any placeholder query as a non-executable template; never present fabricated identifiers as runnable SQL. A proposed probe remains pending until its output is observed.
