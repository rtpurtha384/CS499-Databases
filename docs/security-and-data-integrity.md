# Security and data integrity

[Return to README](../README.md)

The enhancement addresses unsafe broad writes, insufficient input validation and embedded application connection configuration. These safeguards reduce risks but do not constitute a complete production security architecture.

| Risk | Implemented control |
|---|---|
| Embedded connection settings | Application reads `MONGO_URI`, `MONGO_DATABASE`, `MONGO_COLLECTION` from environment configuration; `.env.example` documents the settings |
| Unsafe query operators | Field allowlist and validated `$eq`, `$in`, `$gt`, `$gte`, `$lt`, `$lte` predicates |
| Invalid data | Type, range, required-field and write validation |
| Unintended multi-record changes | `update` and `delete` require a valid ObjectId or 24-character hexadecimal identifier and use single-record operations |
| Broad bulk changes | Separate bulk methods require explicit confirmation, nonempty validated criteria and at most 100 matching identifiers |
| Connection failures | Configuration, connection, validation and operation errors; connection cleanup through context management |

Bulk methods capture matching identifiers and combine them with the original filter before applying changes. This bounds the selected set but does not provide a multi-document transaction or eliminate all concurrency risks. The original repeated animal identifiers are preserved; MongoDB `_id` identifies individual records.

## Remaining limitations

The dashboard lacks production authentication and authorization. A successful database ping is not proof of authorization. Environment variables do not replace secret management, least-privilege database accounts, TLS, audit logging or deployment hardening. Supporting import and benchmark scripts and integration fixtures retain local endpoint constants. Use them only on a dedicated development server. Legacy data anomalies are intentionally retained; stricter validation applies to new writes. No comprehensive penetration test is claimed.

Implementation: [CRUD module](../CRUD_Python_Module.py), [configuration template](../.env.example), [tests](../tests/).
