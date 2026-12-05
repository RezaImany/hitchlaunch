#!/usr/bin/env python3
"""Exercise one free Render service and retain enough metadata to recover its deletion."""

import argparse
import http.client
import io
import json
import os
from pathlib import Path
import re
import subprocess
import time
from urllib.parse import urlencode, urlsplit
from zipfile import ZipFile


ROOT = Path(__file__).resolve().parents[2]
FIXTURE = ROOT / "tests/fixtures/live-render"
REGIONS = {"oregon", "ohio", "virginia", "frankfurt", "singapore"}
NUMBER = r"[1-9][0-9]{0,19}"
SHA = r"[a-f0-9]{40}"
SERVICE_ID = r"srv-[a-z0-9]+"
PASS_STEP = "Publish passing Render evidence"
REQUIRED_CI = {"maintenance / checks", "test (terraform)", "test (tofu)", "lint", "macos",
               "action", "runner image smoke test"}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def matches(pattern, value):
    return isinstance(value, str) and re.fullmatch(pattern, value) is not None


def summary(message):
    print(message, flush=True)
    with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as report:
        report.write(message + "\n\n")


def github(path):
    return subprocess.check_output(["gh", "api", f"repos/{os.environ['GITHUB_REPOSITORY']}/{path}"])


def github_json(path):
    return json.loads(github(path))


def request(host, method, path, headers):
    connection = http.client.HTTPSConnection(host, timeout=15)
    try:
        connection.request(method, path, headers=headers)
        response = connection.getresponse()
        data = response.read(2_000_001)
        require(len(data) <= 2_000_000, f"{host} returned an oversized response")
        return response.status, data
    finally:
        connection.close()


def render(path, method="GET", missing=False):
    status, body = request("api.render.com", method, "/v1" + path, {
        "Authorization": "Bearer " + os.environ["RENDER_API_KEY"],
        "Accept": "application/json",
    })
    if missing and status == 404:
        return None
    require(200 <= status < 300, f"Render {method} {path} returned HTTP {status}")
    return json.loads(body) if body else None


def workspace():
    owner = os.environ.get("RENDER_OWNER_ID", "")
    require(matches(r"(?:usr|tea)-[a-z0-9]+", owner), "Set RENDER_OWNER_ID to the test workspace ID")
    require(render(f"/owners/{owner}")["id"] == owner, "Render returned a different workspace")
    return owner


def listing(path, **filters):
    cursor = ""
    while True:
        page = render(f"/{path}?" + urlencode(dict(filters, limit=100, cursor=cursor) if cursor
                                               else dict(filters, limit=100)))
        require(isinstance(page, list), f"Render {path} returned an invalid list")
        yield from page
        if len(page) < 100:
            return
        next_cursor = page[-1].get("cursor")
        require(next_cursor and next_cursor != cursor, f"Render {path} omitted its next page cursor")
        cursor = next_cursor


def services(owner):
    return [entry["service"] for entry in listing("services", ownerId=owner, includePreviews="true")]


def project_name(run, attempt):
    require(matches(NUMBER, run) and matches(NUMBER, attempt), "Invalid GitHub run ID or attempt")
    prefix = f"hl-{run}-{attempt}"
    require(len(prefix) <= 30, "Test project name exceeds the Render adapter limit")
    return prefix


def write_record(directory, file, data):
    temp = directory / (file + ".tmp")
    temp.write_text(json.dumps(data) + "\n", encoding="utf-8")
    temp.replace(directory / file)


def intent_for(run, attempt, sha, owner, region):
    require(matches(SHA, sha) and region in REGIONS, "Invalid commit or Render region")
    return {"run": run, "attempt": attempt, "sha": sha, "owner": owner, "region": region,
            "project": project_name(run, attempt)}


def service_path(sid):
    require(matches(SERVICE_ID, sid), "Invalid Render service ID")
    return "/services/" + sid


def validate_service(service, intent):
    project = intent["project"]
    details = service["serviceDetails"]
    require(service["ownerId"] == intent["owner"] and service["name"] == f"{project}-web"
            and service["type"] == "web_service" and details["runtime"] == "image"
            and details["plan"] == "free" and details["region"] == intent["region"]
            and details["numInstances"] == 1, "Render service does not match the recorded free fixture")
    env = {item["envVar"]["key"]: item["envVar"]["value"] for item in listing(
        service_path(service["id"]).lstrip("/") + "/env-vars")}
    require(env.get("HITCHLAUNCH_MANAGED") == project and env.get("LIVE_RUN_COMMIT") == intent["sha"],
            "Render service does not carry this run's project and commit markers")
    return service


def project_services(intent):
    project = intent["project"]
    matches_in_workspace = [service for service in services(intent["owner"])
                            if service["name"].startswith(project + "-")]
    require(len(matches_in_workspace) <= 1, "Multiple services match the test project prefix")
    return matches_in_workspace


def resolve_service(intent, recorded_id=None):
    matches_in_workspace = project_services(intent)
    if recorded_id is not None:
        require(not matches_in_workspace or matches_in_workspace[0]["id"] == recorded_id,
                "The workspace service ID differs from the recorded ID")
        service = render(service_path(recorded_id), missing=True)
        if service is None:
            return None
        require(service["id"] == recorded_id, "Render returned a different service ID")
        return validate_service(service, intent)
    if matches_in_workspace:
        return validate_service(matches_in_workspace[0], intent)
    return None


def service_absent(intent, recorded_id):
    matches_in_workspace = project_services(intent)
    require(not matches_in_workspace or matches_in_workspace[0]["id"] == recorded_id,
            "The workspace service ID differs from the recorded ID")
    service = render(service_path(recorded_id), missing=True)
    return not matches_in_workspace and service is None


def cli(project, *args, capture=False):
    return subprocess.run([str(ROOT / "bin/hitchlaunch"), *args], cwd=project, check=True,
                          text=True, stdout=subprocess.PIPE if capture else None).stdout


def preview(project, image, intent):
    output = cli(project, "deploy", "render-main", "--dry-run", "--image", f"web={image}", capture=True)
    print(output, end="")
    method = "POST /v1/services, or PATCH /v1/services/<id>"
    require(output.count(method) == 1, "Expected exactly one Render web service in the preview")
    body = json.JSONDecoder().raw_decode(output[output.index("\n{") + 1:])[0]
    require(body["name"] == intent["project"] + "-web" and body["ownerId"] == intent["owner"]
            and body["type"] == "web_service" and body["autoDeploy"] == "no" and body["image"] == {
                "ownerId": intent["owner"], "imagePath": image}
            and body["serviceDetails"] == {
                "runtime": "image", "plan": "free", "region": intent["region"], "numInstances": 1}
            and sorted(var["key"] for var in body["envVars"]) == [
                "HITCHLAUNCH_MANAGED", "LIVE_RUN_COMMIT", "PORT"],
            "Render preview does not match the expected workspace, name, image and free shape")


def prepare(directory, project, image1, image2):
    owner = workspace()
    # Every running service would either consume quota or need investigation before a new trial.
    require(not services(owner), "The dedicated Render workspace must be empty before provisioning")
    intent = intent_for(os.environ["GITHUB_RUN_ID"], os.environ["GITHUB_RUN_ATTEMPT"],
                        os.environ["GITHUB_SHA"], owner, os.environ.get("RENDER_REGION") or "oregon")
    no_registry_login(intent)
    require(image1 != image2, "Expected two distinct fixture images")
    image_pattern = f"ghcr[.]io/{re.escape(os.environ['GITHUB_REPOSITORY'].lower())}-live-fixture@sha256:[a-f0-9]{{64}}"
    for image in (image1, image2):
        require(matches(image_pattern, image), "Expected a digest from the dedicated fixture package")
    project.mkdir()
    compose = (FIXTURE / "compose.yaml").read_text(encoding="utf-8")
    (project / "compose.yaml").write_text(compose.replace("FIXTURE_IMAGE", image1)
                                         .replace("FIXTURE_COMMIT", intent["sha"]), encoding="utf-8")
    cli(project, "init", "--name", intent["project"], "render")
    config = project / ".hitchlaunch"
    (config / "render/terraform.tfvars").write_text(
        f'owner_id = "{owner}"\nname_prefix = "{intent["project"]}"\nregion = "{intent["region"]}"\n'
        'plan = "free"\nacknowledge_billable_resources = false\n', encoding="utf-8")
    (config / "apps.tfvars").write_text(
        'apps = { web = { host = "render-main", compose = "../compose.yaml" } }\n', encoding="utf-8")
    cli(project, "doctor")
    plan_file = project / "render.tfplan"
    cli(project, "plan", "render", "--out", str(plan_file))
    plan = json.loads(subprocess.check_output(["tofu", "show", "-json", str(plan_file)]))
    changes = plan["resource_changes"]
    expected = {"owner": owner, "region": intent["region"], "plan": "free"}
    require(len(changes) == 1 and changes[0]["address"] == "terraform_data.target"
            and changes[0]["change"]["actions"] == ["create"]
            and changes[0]["change"]["after"]["input"] == expected
            and plan["variables"]["name_prefix"]["value"] == intent["project"]
            and plan["variables"]["acknowledge_billable_resources"]["value"] is False,
            "Render plan does not match the one free workspace target")
    # Render apply checks workspace access and writes the local inventory used by deploy.
    # The first API write happens only after the intent is uploaded.
    cli(project, "apply", "render", "--plan", str(plan_file))
    for image in (image1, image2):
        preview(project, image, intent)
    summary(f"Render commit `{intent['sha']}` · workspace `{owner}` · {intent['region']} · "
            f"`{intent['project']}-web` · one free instance.\n\n"
            f"- Image 1 `{image1}` serves `hitchlaunch-live-v1`.\n"
            f"- Image 2 `{image2}` serves `hitchlaunch-live-v2`.\n\n"
            f"[Run attempt]({os.environ['GITHUB_SERVER_URL']}/{os.environ['GITHUB_REPOSITORY']}"
            f"/actions/runs/{intent['run']}/attempts/{intent['attempt']})")
    write_record(directory, "intent.json", intent)


def https_marker(url, expected, seconds=120):
    endpoint = urlsplit(url)
    require(matches(r"https://[a-z0-9-]+[.]onrender[.]com/?", url), "Invalid Render HTTPS URL")
    deadline = time.monotonic() + seconds
    while True:
        try:
            status, body = request(endpoint.hostname, "GET", "/", {"Cache-Control": "no-cache"})
            if status == 200 and body == expected.encode() + b"\n":
                return
        except (OSError, http.client.HTTPException):
            pass
        require(time.monotonic() < deadline, f"HTTPS endpoint {url} did not serve {expected}")
        time.sleep(4)


def deploy(directory, project, image, phase, scenario):
    intent = json.loads((directory / "intent.json").read_text(encoding="utf-8"))
    record_file = directory / "service.json"
    if phase == "first":
        try:
            cli(project, "deploy", "render-main", "--image", f"web={image}")
        finally:
            service = resolve_service(intent)
            if service:
                write_record(directory, "service.json", {
                    "id": service["id"], "url": service["serviceDetails"]["url"]})
                summary(f"Render service ID `{service['id']}`.")
        require(service, "Render never reported the deployed service")
        expected = "hitchlaunch-live-v1"
    else:
        initial = json.loads(record_file.read_text(encoding="utf-8"))
        cli(project, "deploy", "render-main", "--image", f"web={image}")
        service = resolve_service(intent, initial["id"])
        require(service and service["serviceDetails"]["url"] == initial["url"],
                "Render redeploy did not retain the original service and HTTPS endpoint")
        expected = "hitchlaunch-live-v2"

    require(service.get("imagePath") == image, "Render service does not report the expected image digest")
    url = service["serviceDetails"]["url"]
    if scenario == "health-failure":
        https_marker(url, "deliberate-health-check-failure", seconds=15)
        raise ValueError("The rehearsal endpoint unexpectedly served the deliberately wrong marker")
    https_marker(url, expected)
    summary(f"HTTPS verified `{expected}` at `{url}`.")


def no_registry_login(intent):
    # The fixture is public and creates no registry credentials. The CLI's destroy also looks
    # for logins sharing this prefix, so insist there are none before calling it.
    prefix = f"hitchlaunch {intent['project']} "
    require(not any(login["name"].startswith(prefix) for login in listing(
        "registrycredentials", ownerId=intent["owner"])), "Unexpected Render registry login in the run namespace")


def clean(intent, recorded_id, project=None):
    require(workspace() == intent["owner"], "Recorded workspace differs from the configured test workspace")
    no_registry_login(intent)
    service = resolve_service(intent, recorded_id)
    if service:
        recorded_id = service["id"]
    destroy_error = None
    if project is not None and service:
        try:
            cli(project, "destroy", "render")
        except subprocess.CalledProcessError as error:
            destroy_error = error
    elif service:
        render(service_path(recorded_id), method="DELETE", missing=True)

    for _ in range(10):
        if recorded_id is None:
            # A create request in flight when its runner stopped can become visible later.
            service = resolve_service(intent)
            if service:
                recorded_id = service["id"]
                render(service_path(recorded_id), method="DELETE", missing=True)
        elif service_absent(intent, recorded_id):
            break
        time.sleep(5)
    absent = (service_absent(intent, recorded_id) if recorded_id is not None
              else resolve_service(intent) is None)
    require(absent, f"Cleanup may have left {recorded_id or intent['project']}")
    no_registry_login(intent)
    summary(f"Render cleanup verified for `{intent['project']}`"
            + (f" (service `{recorded_id}` is absent)." if recorded_id else " (no service found)."))
    return destroy_error


def artifact(run, label, filename, required=True):
    response = github_json(f"actions/runs/{run}/artifacts?" + urlencode({"name": label}))
    if response["total_count"] == 0 and not required:
        return None
    require(response["total_count"] == 1, f"Expected exactly one recovery artifact named {label}")
    item = response["artifacts"][0]
    require(not item["expired"] and item["size_in_bytes"] < 32_000, f"Invalid recovery artifact {label}")
    with ZipFile(io.BytesIO(github(f"actions/artifacts/{item['id']}/zip"))) as archive:
        member = archive.getinfo(filename)
        require(member.file_size < 8_000, f"Oversized recovery record {filename}")
        return json.loads(archive.read(member))


def trusted_actions():
    return {github_json(f"actions/workflows/{file}")["id"]: event for file, event in
            (("ci.yml", "push"), ("live.yml", "workflow_dispatch"))}


def trusted_run(run, allowed):
    return (allowed.get(run["workflow_id"]) == run["event"] and run["head_branch"] == "main"
            and (run.get("head_repository") or {}).get("id") == run["repository"]["id"]
            and run["repository"]["full_name"].lower() == os.environ["GITHUB_REPOSITORY"].lower())


def recover(run, attempt):
    prefix = project_name(run, attempt)
    original = github_json(f"actions/runs/{run}/attempts/{attempt}")
    require(trusted_run(original, trusted_actions()) and original["status"] == "completed",
            "Recovery requires a finished trusted main CI or manual run attempt")
    intent = artifact(run, prefix + "-intent", "intent.json")
    require(intent == intent_for(run, attempt, original["head_sha"], workspace(), intent["region"]),
            "The recovery record does not match the run attempt and configured workspace")
    record = artifact(run, prefix + "-service", "service.json", required=False)
    clean(intent, record["id"] if record else None)


def audit():
    owner = workspace()
    leftovers = services(owner)
    if leftovers:
        summary("Render audit found services in the dedicated test workspace:\n\n" + "\n".join(
            f"- {json.dumps(s['name'])} ({json.dumps(s['id'])})" for s in leftovers))
        raise ValueError("Investigate the services and use recovery for a recorded test run")
    summary(f"Render audit found no services in `{owner}`.")


def release_gate(wait):
    sha = os.environ["GITHUB_SHA"]
    allowed = trusted_actions()
    deadline = time.monotonic() + wait
    while True:
        offline_passed = False
        live_link = None
        for workflow_id, event in allowed.items():
            query = urlencode({"branch": "main", "head_sha": sha, "event": event, "per_page": 100})
            for run in github_json(f"actions/workflows/{workflow_id}/runs?{query}")["workflow_runs"]:
                if run["head_sha"] != sha or not trusted_run(run, allowed):
                    continue
                status_url = f"actions/runs/{run['id']}/jobs?filter=latest&per_page=100"
                jobs = github_json(status_url)["jobs"]
                if event == "push":
                    offline_passed |= REQUIRED_CI <= {job["name"] for job in jobs if job["conclusion"] == "success"}
                for job in jobs:
                    if (job["name"].endswith(" / Render lifecycle") and job["conclusion"] == "success"
                            and any(step["name"] == PASS_STEP and step["conclusion"] == "success"
                                    for step in job["steps"])):
                        live_link = live_link or job["html_url"]
        if offline_passed and live_link:
            summary(f"[Passing Render lifecycle for `{sha}`]({live_link}).")
            with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as output:
                output.write(f"run-url={live_link}\n")
            return
        missing = "required CI" if not offline_passed else "Render lifecycle"
        require(time.monotonic() < deadline, f"No passing {missing} for release commit {sha}")
        time.sleep(30)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    prepare_args = commands.add_parser("prepare")
    prepare_args.add_argument("images", nargs=2)
    deploy_args = commands.add_parser("deploy")
    deploy_args.add_argument("phase", choices=("first", "second"))
    deploy_args.add_argument("image")
    deploy_args.add_argument("scenario", choices=("verify", "health-failure", "interrupt"))
    commands.add_parser("cleanup")
    recovery = commands.add_parser("recover")
    recovery.add_argument("run")
    recovery.add_argument("attempt")
    commands.add_parser("audit")
    commands.add_parser("release-gate")
    args = parser.parse_args()

    directory = Path(os.environ["RUNNER_TEMP"]) / "live-render"
    project = directory / "project"
    if args.command == "prepare":
        directory.mkdir(mode=0o700)
        prepare(directory, project, *args.images)
    elif args.command == "deploy":
        deploy(directory, project, args.image, args.phase, args.scenario)
    elif args.command == "cleanup":
        try:
            intent = json.loads((directory / "intent.json").read_text(encoding="utf-8"))
            record_file = directory / "service.json"
            record = json.loads(record_file.read_text(encoding="utf-8")) if record_file.exists() else {}
            destroy_error = clean(intent, record.get("id"), project)
        except Exception:
            summary("Render cleanup could not be verified. Use the run ID and attempt in Render recovery.")
            raise
        if destroy_error:
            raise destroy_error
    elif args.command == "recover":
        recover(args.run, args.attempt)
    elif args.command == "audit":
        audit()
    else:
        release_gate(1500)


if __name__ == "__main__":
    try:
        main()
    except (ValueError, KeyError, OSError, subprocess.CalledProcessError, http.client.HTTPException) as error:
        raise SystemExit(str(error)) from error
