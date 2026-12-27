# Read-only Outlook preview (implementation preview)

ARGUS can use a separately obtained short-lived delegated Microsoft Graph OAuth
access token. The user must have permission to connect the account and provider
configuration. This is a token-based preview, not a bundled OAuth sign-in flow,
background synchronization or verification of any private mailbox.

Use your own approved application registration/OAuth client to obtain a
Microsoft Graph delegated token for **Mail.ReadBasic** (unread mail) or
**Calendars.ReadBasic** (calendar). Do not use passwords, refresh tokens or
application-wide credentials. Some organizations require administrator consent.
Enable external connections in ARGUS, paste the token into the appropriate
Outlook tab, and approve a single request. The token is cleared from the input
and is never written to disk by ARGUS. No refresh or silent reauthentication.

Only GET requests to graph.microsoft.com are supported:
- One inbox unread page, up to 20 subjects, sender display names, UTC reception
  timestamps and importance. No body, attachments, deletion, marking read or
  mail sending. The first page is not the entire inbox or a total unread count.
- One default-calendar view page for the next seven days, up to 20 event
  subjects, UTC date/time intervals and all-day flag. No calendar writes,
  attendee lists, event notes or synchronization to the local planner.

Preview data is held in memory, discarded by Clear or privacy lock, and labelled
expired after 15 minutes for briefing use. Scheduled briefings never include
these previews. Manually approved briefings can contain private metadata; review
before saving or speaking. Closing or clearing a preview cannot revoke an
already issued HTTP request or its OAuth token at Microsoft.

Official protocol references:
- https://learn.microsoft.com/graph/api/user-list-messages?view=graph-rest-1.0
- https://learn.microsoft.com/graph/api/user-list-calendarview?view=graph-rest-1.0

Live private-account tests and an integrated OAuth sign-in/refresh workflow remain
outstanding; no account credentials have been used in development.

## Local metadata summary

A separately approved fresh unread-mail or calendar metadata preview can be copied into the editable local AI draft. Review displayed sender names, subject and date details before approval and redact the draft before submitting. Tokens, email bodies, addresses, attachments and additional pages are not included. Cache previews expire after 15 minutes for handoff; nothing is sent automatically, and the local chat draft is not overwritten.
