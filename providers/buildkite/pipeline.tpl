# Written by hitchlaunch ci init buildkite. Runs hitchlaunch in its runner image, with this project's
# state and secrets, in a build you start by hand (New Build, with HITCHLAUNCH_RUN in its environment,
# default up) or by a schedule. It needs an agent that can run Docker.
#
# - Pipeline settings > Environment Variables (or a Buildkite secret): HITCHLAUNCH_BUNDLE, with the
#   output of hitchlaunch ci secrets --print.
# - For a wait for capacity (hitchlaunch ci wait), add a schedule every 30 minutes with the
#   environment HITCHLAUNCH_RUN set to "ci resume", and remove it when the wait is over.
# The image has OpenTofu, so the project has to use OpenTofu too.
steps:
  - label: hitchlaunch
    command:
      - /opt/hitchlaunch/bin/hitchlaunch ci restore
      - /opt/hitchlaunch/bin/hitchlaunch $${HITCHLAUNCH_RUN:-up}
    concurrency: 1
    concurrency_group: hitchlaunch
    plugins:
      - docker#v5.11.0:
          image: @IMAGE@
          entrypoint: ""
          shell: ["/bin/sh", "-e", "-c"]
          environment:
            - HITCHLAUNCH_BUNDLE
            - HITCHLAUNCH_RUN
