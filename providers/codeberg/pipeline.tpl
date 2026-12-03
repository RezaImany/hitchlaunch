# Written by hitchlaunch ci init codeberg. Runs hitchlaunch in its runner image, with this project's
# state and secrets, from Actions > hitchlaunch > Run workflow (Forgejo Actions; it never runs on a push).
#
# - Repository Settings > Actions > Secrets: HITCHLAUNCH_BUNDLE, with the output of
#   hitchlaunch ci secrets --print.
# - For a wait for capacity (hitchlaunch ci wait), add a schedule: trigger and run the workflow with
#   run set to "ci resume" every 30 minutes, and remove it when the wait is over.
# Codeberg's runners take the label docker. The image has OpenTofu, so the project has to use OpenTofu too.
name: hitchlaunch

on:
  workflow_dispatch:
    inputs:
      run:
        description: The hitchlaunch command to run
        default: up

concurrency:
  group: hitchlaunch

jobs:
  hitchlaunch:
    runs-on: docker
    container:
      image: @IMAGE@
    steps:
      - uses: https://code.forgejo.org/actions/checkout@v4
      - name: restore
        run: /opt/hitchlaunch/bin/hitchlaunch ci restore
        env:
          HITCHLAUNCH_BUNDLE: ${{ secrets.HITCHLAUNCH_BUNDLE }}
      - name: hitchlaunch
        # the input goes through the environment, never into the script text
        run: |
          read -ra args <<< "$HITCHLAUNCH_RUN"
          /opt/hitchlaunch/bin/hitchlaunch "${args[@]}"
        env:
          HITCHLAUNCH_BUNDLE: ${{ secrets.HITCHLAUNCH_BUNDLE }}
          HITCHLAUNCH_RUN: ${{ inputs.run }}
