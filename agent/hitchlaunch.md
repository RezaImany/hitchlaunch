# Adopt HitchLaunch with a coding agent

The maintained adoption instructions are the [HitchLaunch skill](../skills/hitchlaunch/SKILL.md). It covers preparing a new app and moving an existing HitchLaunch project to CI/CD. `hitchlaunch agent` embeds that same skill and the workflow template in project instructions for Codex, Cursor or Copilot.

Give your coding agent this request while working in your app's repository:

> Read https://raw.githubusercontent.com/rezaimany/hitchlaunch/main/skills/hitchlaunch/SKILL.md and use it to prepare this app for HitchLaunch. Inspect the app and preserve its existing services, data and deployment settings. Help me choose any missing providers and connect the building blocks the app needs. Prepare reviewable deployment and CI/CD files, run the available checks, and list the credentials and any state migration or provisioning I must complete. Keep secret values out of chat and Git. Prepare the integration without deploying it.

No local HitchLaunch installation is needed for this route. The agent reads the skill and pinned templates, prepares files, and gives you the credential handoff. You choose providers and add secret values through your own account interfaces.

If you already have HitchLaunch installed, run one of these in the app's Git repository to write the instructions your agent reads:

```bash
hitchlaunch agent codex
hitchlaunch agent cursor
hitchlaunch agent copilot
```

Codex gets a managed section in `AGENTS.md`, Cursor gets `.cursor/rules/hitchlaunch.mdc`, and Copilot gets a managed section in `.github/copilot-instructions.md`. Existing content outside the managed sections is preserved. The reusable `SKILL.md` is also available directly in this repository; the generator does not install a global skill.

For an app already deployed with HitchLaunch, follow the [CI migration guide](../docs/adopt-in-ci.md). For the terminal wizard route, follow [Getting started](../docs/getting-started.md).
