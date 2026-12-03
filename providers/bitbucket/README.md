# Bitbucket Pipelines

| | |
|---|---|
| **Status** | ✅ Pipeline written from a template (not yet run on a real account) |
| **Category** | IaC state, CI & registries |
| **Engine** | `ci` (`hitchlaunch ci init bitbucket` writes bitbucket-pipelines.yml) |
| **Free tier** | 50 build minutes a month for a free workspace |
| **Card required** | no |

```bash
hitchlaunch ci init bitbucket                    # writes bitbucket-pipelines.yml
hitchlaunch ci secrets --print            # the bundle: what CI needs and git doesn't have
```

1. Put the bundle in the CI's secret **HITCHLAUNCH_BUNDLE**: Repository settings > Pipelines > Repository variables, secured.
2. Commit and push the pipeline, and run it: Pipelines > Run pipeline > Custom: hitchlaunch.

The pipeline runs HitchLaunch's runner image (`ghcr.io/rezaimany/hitchlaunch`, pinned like the project),
restores the bundle and runs the command. It never runs on a push: a deploy from CI is something you
start, or schedule. It is a `custom` pipeline, so it runs only by hand or on a schedule. It needs the state in a store both this machine and CI reach
(`hitchlaunch state init`), as [docs/ci.md](../../docs/ci.md) explains. The template is
`pipeline.tpl` here; `@IMAGE@` is the only placeholder.

Build minutes are shared across the workspace.
