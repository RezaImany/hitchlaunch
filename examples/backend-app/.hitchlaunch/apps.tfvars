# Apps that `hitchlaunch up` and `hitchlaunch deploy` run. Paths are relative to this folder.

# Where they may run, in order: `hitchlaunch up` takes the first that runs the project already
# or has room to make it, and goes on to the next when one is out of capacity. Leave it out
# to use every stack you have set up, Oracle first.
# targets = ["oci", "northflank"]

apps = {
  api = {
    compose = "../compose.yaml"
    # Pin the app to one target instead (<provider>-<instance>; `hitchlaunch inventory` lists them):
    # host = "oci-main"

    # Secrets for the app, copied to the host as .env next to the compose file.
    # Keep the file in this folder: *.env files are git-ignored.
    # env_file = "api.env"
  }
}

# For a private image, log in before pulling. The token is read from GHCR_TOKEN in
# your environment or in .hitchlaunch/.env.
# registries = {
#   "ghcr.io" = { username = "your-github-user", password_env = "GHCR_TOKEN" }
# }
