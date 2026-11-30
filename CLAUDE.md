# overleaf-sync: notes for agents

- **Never commit an Overleaf token** (`olp_…`) to this or any repo. This repo is public, and a token committed here once leaked (commit dc4e054, removed in a03f2a4).
- The current token lives at `~/.mcp-auth/overleaf/git-token`, synced via Box (`mcp-auth/overleaf/git-token`). Read it from there; don't ask for it or copy it.
- On "Authentication failed" from `git.overleaf.com`, follow **Token storage → When authentication fails** in README.md. Set secrets by piping over stdin (`gh secret set OVERLEAF_GIT_TOKEN -R owner/repo < ~/.mcp-auth/overleaf/git-token`), never with `--body` and never by echoing the token.
