# Written by hitchlaunch ci init bitbucket. Runs hitchlaunch in its runner image, with this project's
# state and secrets, from Pipelines > Run pipeline > Custom: hitchlaunch (it never runs on a push).
#
# - Repository settings > Pipelines > Repository variables: HITCHLAUNCH_BUNDLE, secured, with the
#   output of hitchlaunch ci secrets --print.
# - The variable HITCHLAUNCH_RUN is the command (up, status, ...). For a wait for capacity
#   (hitchlaunch ci wait), add a schedule (Pipelines > Schedules) for the custom pipeline with
#   HITCHLAUNCH_RUN set to "ci resume", every 30 minutes, and remove it when the wait is over.
# The image has OpenTofu, so the project has to use OpenTofu too.
image: @IMAGE@

pipelines:
  custom:
    hitchlaunch:
      - variables:
          - name: HITCHLAUNCH_RUN
            default: up
      - step:
          name: hitchlaunch
          script:
            - /opt/hitchlaunch/bin/hitchlaunch ci restore
            - /opt/hitchlaunch/bin/hitchlaunch $HITCHLAUNCH_RUN
