# Live tests

The seven required pull request checks run without provider credentials. HitchLaunch records a
provider as `verified: live` after a real-account run proves deployment and cleanup. The run report
belongs in the provider README under **Live runs**.

## Prepare the Render test workspace

1. Set up an empty, dedicated Render Hobby workspace. Record its owner, recovery contact, region,
   service limit and included usage in your private notes. Review the Billing page before the
   first runs. Render currently documents 25 total services on the current Hobby plan and 750 free
   instance-hours per workspace each month. Use a workspace without a payment method or configure
   the lowest supported spend limit. The fixture uses one free web service and no paid features.
   [Render plan limits](https://render.com/docs/platform-features-by-plan) · [Free instance limits](https://render.com/docs/free)
2. In GitHub's `live` environment, set the `RENDER_OWNER_ID` variable and add the dedicated
   `RENDER_API_KEY` secret. The key needs to read the workspace, services and registry credentials
   and manage services in the test workspace. Choose the smallest scope Render offers for these
   operations. The optional `RENDER_REGION` variable defaults to `oregon`. Restrict `live` to
   `main` and require approval from a maintainer who can approve the initial runs.
   [Render API authentication](https://api-docs.render.com/reference/authentication) · [GitHub environments](https://docs.github.com/en/actions/how-tos/deploy/configure-and-manage-deployments/manage-environments)
3. Dispatch the [live workflow](../.github/workflows/live.yml) on `main`, with `render` and
   `verify`. The build job pushes both fixture images to the dedicated
   `ghcr.io/<owner>/<repository>-live-fixture` package before the lifecycle waits for approval.
   On first use, make that fixture package public in its package settings so Render can pull by
   digest. Approve the lifecycle after confirming quota and package access. A missing provider key
   produces a skipped result in the summary. [Container registry visibility](https://docs.github.com/en/packages/learn-github-packages/configuring-a-packages-access-control-and-visibility)

## What a run proves

- `doctor` and the Render API confirm workspace access and an empty service quota. The workflow
  reviews a saved plan containing one local target and applies it. Render's `apply` checks access
  and writes the deployment inventory. The workflow checks both deployment previews for one
  free instance, the expected workspace and name, and the exact fixture digests.
- The run writes a recovery record before the first deployment can create
  `hl-<run-id>-<attempt>-web`. It checks Render's deploy readiness and retries HTTPS until the
  endpoint serves `hitchlaunch-live-v1`. The second deployment uses the same project and verifies
  the original Render service ID, URL and new response body `hitchlaunch-live-v2`.
- The cleanup step runs after success or failure, calls `hitchlaunch destroy render` when the
  test service exists, and verifies absence through the Render API. The summary records the
  commit, region, both image digests, service ID, endpoint checks and cleanup result. The recovery
  artifacts contain workspace and run identifiers and are retained for 90 days. Credentials stay
  in the environment and the disposable runner holds the local OpenTofu files.

## Rehearse failure and recover

1. Dispatch `health-failure` to expect a deliberately wrong response after the first deployment.
   The run should fail its HTTPS check and report verified cleanup.
2. Dispatch `interrupt` and wait for the pause after the service ID is saved. Cancel the run to
   exercise the normal cancellation cleanup, or force-cancel it to rehearse lost-runner recovery.
   Once the original attempt finishes, dispatch
   [Render recovery and audit](../.github/workflows/live-recovery.yml) on `main` with the original
   run ID and attempt number. Approve it in `live`. Recovery verifies the original trusted run,
   configured workspace, exact service name, both ownership markers and the recorded service ID.
   If interruption prevented recording the ID, recovery uses the pre-deployment record and Render's
   service metadata to identify it. Retry the same recovery to confirm the service is still absent.
3. Review any leftover in the Render dashboard. Escalate a mismatch or expired recovery record to
   the workspace owner for a separate review. Preserve the run URL and record what was removed.
4. Add the successful lifecycle and rehearsal results to the [Render provider guide](../providers/render/README.md).
   Include the date, commit, region, two digests, endpoint checks, cleanup result and run links.

## Post-merge, release and maintenance

After the manual lifecycle and both cleanup rehearsals are verified, set the repository Actions
variable `LIVE_RENDER_POST_MERGE=true`. A push to `main` must pass the seven offline checks before
the Render lifecycle considers the whole push range. Render adapter, shared deployment, fixture,
workflow and unpublished release changes qualify. Documentation edits use regular CI. Provider
lifecycles added later should each run when shared code affects them. Give each new provider
account its own approval and account-specific queue.

All Render provisioning, recovery and audits share an account queue. GitHub retains up to 100
waiting jobs. The Actions page shows overflow cancellations, and each completed lifecycle
identifies its exact commit. The release gate checks the existing offline results and requires a
passing verification-mode lifecycle on the commit that will be tagged. The release links that job.

For daily orphan reporting, configure `live-audit` with the same `RENDER_OWNER_ID` and a separate
read-only `RENDER_API_KEY`, restrict it to `main`, and set `LIVE_RENDER_AUDIT=true` at repository
level. Any service in the dedicated workspace raises a failed audit for maintainer review. Review
hosted CI timings, flaky tests and Dependabot PRs during weekly maintenance. Once post-merge testing
is enabled, weekly maintenance prunes fixture-package versions whose run tags have aged past 30
days. The repository needs package admin access for version deletion.

The first provider rotation slot is Render. Record the dedicated account and safe teardown for each
additional provider before adding it to the schedule. For pre-merge cases that need real evidence,
run reviewed code with an independently approved test account and attach a report for the exact PR
commit. Keep fork checks on the credential-free path.
