# Security policy

DocFlow is a local portfolio application, not a hardened multi-tenant service.
Keep its default loopback binding. Do not submit company documents or credentials
in public issues. Use GitHub's private vulnerability reporting if it is enabled,
or contact the repository owner privately before disclosing sensitive details.

## Boundaries

- Browser sessions provide ownership isolation, not verified user accounts.
- Use an administrator-controlled exact provider URL allowlist when binding to
  a network interface. DNS checks reject non-global destinations except explicit
  loopback services; this is not DNS pinning or complete SSRF prevention.
- HTTP redirects are not followed; proxy environment variables are disabled by
  the provider client. Private metadata endpoints are not permitted.
- Uploaded DOCX files are bounded, parsed without entity/network resolution and
  checked for unsafe part names, DTDs and external object/template relationships.
  Ordinary HTTP(S) hyperlinks remain: review them before opening exported files.
- Template metadata and some package contents are retained; inspect exports
  before distribution. No antivirus or sandboxed office renderer is included.
- Jobs have global and per-session queue caps; documents have a per-session cap.
  A reverse proxy must bound chunked multipart bodies and enforce global disk,
  user and request quotas for shared deployment.
- Logs contain event types and random identifiers, not document text or tokens.
  Provider errors redact the configured token; do not assume arbitrary provider
  text is safe to forward to external monitoring.

## Credentials

Never commit `.env`, tokens, model caches or runtime documents. `.env.example`
is documentation; the app does not automatically load it. API credentials are
entered separately in browser settings; localStorage persistence is opt-in.

An API credential was found in the pre-Git source during the initial audit and
removed before the first commit. Its provider/revocation state has not been
verified. The diagnostic script used Google's compatible API endpoint. The owner
is advised to locate that credential in [Google AI Studio](https://aistudio.google.com/apikey)
or the associated [Google Cloud credentials console](https://console.cloud.google.com/apis/credentials),
revoke/delete it, create a replacement if needed and review quota/usage. Do not
paste the old or replacement key into this repository. No claim of revocation is made.

## Automated checks

CI runs full-history Gitleaks with redacted output and pip-audit on the pinned
runtime lock. These detect known patterns/advisories, not every secret or flaw.
Report new findings; do not suppress checks just to obtain a green build.

## Source licensing

No open-source license has been granted for DocFlow source. Public visibility
does not itself grant broad reuse rights. Third-party dependencies and the
separately downloaded model retain their own licenses.
