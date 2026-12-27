# GitHub integration (development preview)

The Coding section provides three distinct read-only tools:

- **Local Git status:** select an ordinary local repository. The application
  displays tracked status without uploading or changing tracked files.
- **Public GitHub repository:** enter `owner/repository` or its direct HTTPS
  GitHub repository URL. The public API needs no token.
- **Authorized GitHub repository:** optionally supply a fine-grained personal
  access token created for the repository you own or are authorized to access.
  Limit the token to the necessary selected repositories and read-only
  Metadata permission. Refer to GitHub's official
  [repository endpoint documentation](https://docs.github.com/en/rest/repos/repos?apiVersion=2026-03-10#get-a-repository).

## Credential and request controls

Save the token via the masked token field inside ARGUS. The application uses
Windows Credential Manager; it does not write the token to the project,
application databases, prompts, exports or logs. There is no plaintext
fallback. Saving a token does not validate it against GitHub. A separate
request confirmation is required before the application reads the saved token
and makes a fixed GET to `https://api.github.com/repos/{owner}/{repo}`.

Both external workflows require optional external connections to be enabled,
followed by the individual request approval. The result contains repository
identity, visibility, default branch, counts, archived status and UTC
last-push/retrieval timestamps. It is a snapshot, not a continuous connection.
GitHub's open-item count includes issues and pull requests.

A missing token, invalid permissions, nonpublic resource in public mode, moved
repository, rate limit or provider outage is reported as unavailable. No
redirect-following is enabled for authenticated requests. There are no
repository write, remote clone, push, delete or issue-creation operations in
this preview. Removing a saved local token does not revoke it at GitHub.

## Verification

Actual public API lookup passed in
[52116287866](https://github.com/ThomasMelody007/ARGUS_assistant/actions/runs/52116287866)
against the public example repository without a token. Private transport and
vault UI have fixture-based tests; no user-specific token was supplied for
live private-repository verification. Do not paste tokens into a chat or
commit them. Use the local Windows credential UI only.
