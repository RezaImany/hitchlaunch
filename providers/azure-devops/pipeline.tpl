# Written by hitchlaunch ci init azure-devops. Runs hitchlaunch in its runner image, with this
# project's state and secrets, when you run the pipeline (Run pipeline, and choose the command).
# It never runs on a push or a pull request.
#
# - Pipelines > Library, or the pipeline's Variables: HITCHLAUNCH_BUNDLE, kept secret, with the
#   output of hitchlaunch ci secrets --print. A secret variable has to be passed to a step on purpose,
#   as the env: lines below do.
# - For a wait for capacity (hitchlaunch ci wait), add a scheduled run every 30 minutes with the
#   parameter run set to "ci resume", and remove it when the wait is over.
# The image has OpenTofu, so the project has to use OpenTofu too.
trigger: none
pr: none

parameters:
  - name: run
    displayName: The hitchlaunch command to run
    type: string
    default: up

pool:
  vmImage: ubuntu-24.04

container:
  image: @IMAGE@

steps:
  - script: /opt/hitchlaunch/bin/hitchlaunch ci restore
    displayName: restore
    env:
      HITCHLAUNCH_BUNDLE: $(HITCHLAUNCH_BUNDLE)
  - script: /opt/hitchlaunch/bin/hitchlaunch ${{ parameters.run }}
    displayName: hitchlaunch
    env:
      HITCHLAUNCH_BUNDLE: $(HITCHLAUNCH_BUNDLE)
