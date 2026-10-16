# Phase 5

Built: real-data dashboard and business usage by 7/30/90-day range; plan create/edit/publish; current subscription management and effective availability; manual payment recording, separate verify/reject/void actions, immutable financial fields and formula-safe CSV export; CLI retention cleanup and stale pending-generation recovery. Business lists filter subscription record status. No payment gateway or automatic subscription activation exists.

Roles: admins may read billing and record pending payments; plan edits, subscription changes, payment verification/rejection/void/export require super-admin. A recorder cannot verify their own record when another active super-admin exists. The sole-super-admin exception emits a warning and audit flag. User-administration and verification share a transaction lock to serialize the exception check.

Evidence: `reports/phase-5.txt` records all lint/types, PostgreSQL migration round trips, tests, distribution/production builds, bundle budget and browser flows. Payment tests cover pending/verified separation, self-verification rule, direct-DB immutable-field enforcement, reasoned void, roles, money integer validation and CSV formula protection. Tests also check expired subscriptions, aggregate counts and retention/recovery without double-counting. Chromium records a pending payment and explicitly verifies it through its confirmation dialog.

Decisions: V1 supports INR/paise only; future currencies need explicit minor-unit rules. Payment verification does not activate a subscription. Subscription changes are super-admin-only as the safest interpretation of billing permissions. History cannot be hard-deleted; corrections void and replace. No optional reminder dashboard added.

Remaining/manual: independent bank/UPI/cash verification; schedule cleanup and backups on the VPS; select/confirm production AI account settings and domain. Local tests are not a remote CI or deployment claim.

Understand: an entry is an accounting record, not evidence money arrived. Verification is a second authorized event. Aggregate counters report actual recorded attempts/successes/failures; cleanup can finalize a request interrupted by a process crash without requesting AI again.

Failures fixed during verification: query-string date ranges required an integer enum instead of integer Literal parsing; PostgreSQL SUM(bigint) returns Decimal, so aggregate counters are explicitly converted to JSON integers rather than serialized strings. Tests retain strict expected counts/types.
