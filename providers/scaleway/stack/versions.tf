terraform {
  required_version = ">= 1.6"

  # No provider: the Serverless Containers API makes the containers, and bin/hitchlaunch calls
  # it (see main.tf).

  # Local state by default (bin/hitchlaunch and hybrid/ read it from here).
  # For a remote backend, see docs/architecture.md#state.
}
