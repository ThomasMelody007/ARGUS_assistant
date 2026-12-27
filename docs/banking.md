# Authorised Open Banking preview (development)

Finance → Authorised bank balance preview supports a single, read-only TrueLayer Data v3 balance request. This is not a complete Open Banking integration, OAuth registration, background sync or regulated account-information service.

Requirements: your own eligible TrueLayer Data v3 registration, completed provider consent/authorisation flow, authorised Connection-Id and connected account ID, and a short-lived client-credentials bearer token scoped for data access. Enable external requests in ARGUS Settings. Never paste credentials into chat, GitHub or logs. Use the masked desktop fields; they are cleared when the request begins. Sandbox is the default and test data is labelled. Production is a separate explicit selection. This app does not initiate a bank authorisation journey, obtain tokens, bypass consent, request additional scopes or initiate payments.

The request uses GET only to the official fixed TrueLayer host and documented connected-account balance path, with token and connection header. No custom endpoints, redirects or automatic retries. It shows current and available amounts separately; current excludes pending transactions, and available may include an overdraft. Only GBP, EUR, USD and AUD two-decimal minor-unit conversion is supported. Missing amounts and unsupported currencies are not invented. Retrieval time is recorded, not a bank observation timestamp. The preview is in memory only and never updates the manual ledger.

Actual provider credentials and account authorisation are not available for development verification. Automated tests use a transport fixture. Provider limits apply; no end-user IP header is collected or supplied to circumvent them.

Official references:
- https://docs.truelayer.com/docs/enable-your-users-to-connect-their-bank-account
- https://docs.truelayer.com/reference/connected-accounts-get-balance
- https://docs.truelayer.com/docs/data-v3-errors

Next: authorised account list and settled transaction retrieval, with strict schema validation and independently approved reconciliation/import. Full production eligibility, consent, credentials, testing and regulatory review are external prerequisites.
