# Written by hitchlaunch ci init circleci. Runs hitchlaunch in its runner image, with this project's
# state and secrets, when a pipeline is triggered by hand or by a schedule: it never runs on a push.
#
# - Project Settings > Environment Variables: HITCHLAUNCH_BUNDLE, with the output of
#   hitchlaunch ci secrets --print.
# - Trigger it from Project > Trigger Pipeline (or the API), with the parameter hitchlaunch-run set to
#   the command (up, status, ...). For a wait for capacity (hitchlaunch ci wait), add a scheduled
#   trigger every 30 minutes with hitchlaunch-run set to "ci resume", and remove it when the wait is over.
# The image has OpenTofu, so the project has to use OpenTofu too.
version: 2.1

parameters:
  hitchlaunch-run:
    type: string
    default: up

jobs:
  hitchlaunch:
    docker:
      - image: @IMAGE@
    steps:
      - checkout
      - run:
          name: restore
          command: /opt/hitchlaunch/bin/hitchlaunch ci restore
      - run:
          name: hitchlaunch
          command: /opt/hitchlaunch/bin/hitchlaunch << pipeline.parameters.hitchlaunch-run >>

workflows:
  hitchlaunch:
    when:
      or:
        - equal: [api, << pipeline.trigger_source >>]
        - equal: [scheduled_pipeline, << pipeline.trigger_source >>]
    jobs:
      - hitchlaunch
