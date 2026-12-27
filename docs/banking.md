# Authorised Open Banking preview (development)

Finance → Authorised bank balance preview supports individually authorised read-only TrueLayer Data v3 connected-account discovery and balance requests. This is not a complete Open Banking integration, OAuth registration, background sync or regulated account-information service.

Requirements: your own eligible TrueLayer Data v3 registration, completed provider consent/authorisation flow, authorised Connection-Id and connected account ID, and a short-lived client-credentials bearer token scoped for data access. Enable external requests in ARGUS Settings. Never paste credentials into chat, GitHub or logs. Use the masked desktop fields; they are cleared when the request begins. Sandbox is the default and test data is labelled. Production is a separate explicit selection. This app does not initiate a bank authorisation journey, obtain tokens, bypass consent, request additional scopes or initiate payments.

Account discovery uses GET /v3/connected-accounts?type=account. The provider returns at most 50 accounts; pagination is not yet active. Only opaque provider IDs, account type, customer segment and currency are kept in the transient preview; names, IBANs, sort codes and account numbers are discarded. Selecting an account fills the masked ID field, but a separate balance request requires new explicit consent and credential entry. Changing environment clears the preview and credentials.

The balance request uses GET only to the official fixed TrueLayer host and documented connected-account balance path, with token and connection header. No custom endpoints, redirects or automatic retries. It shows current and available amounts separately; current excludes pending transactions, and available may include an overdraft. Only GBP, EUR, USD and AUD two-decimal minor-unit conversion is supported. Missing amounts and unsupported currencies are not invented. Retrieval time is recorded, not a bank observation timestamp. The preview is in memory only and never updates the manual ledger.

Actual provider credentials and account authorisation are not available for development verification. Automated tests use a transport fixture. Provider limits apply; no end-user IP header is collected or supplied to circumvent them.

Official references:
- https://docs.truelayer.com/docs/enable-your-users-to-connect-their-bank-account
- https://docs.truelayer.com/reference/connected-accounts-get-balance
- https://docs.truelayer.com/reference/get-accounts
- https://docs.truelayer.com/docs/get-all-user-accounts
- https://docs.truelayer.com/docs/data-v3-errors

Next: authorised settled transaction retrieval, with strict schema validation and independently approved reconciliation/import. Full production eligibility, consent, credentials, testing and regulatory review are external prerequisites.
