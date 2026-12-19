#!/usr/bin/env python3
"""Upgrade-test a config as a throwaway DRAFT (fresh template/service/volume UUIDs),
then templateDeployV2 the draft into a NEW My Projects project. Never deploys the
published template id (stats). Usage: draft_upgrade.py solo|relay <keychain-service> [tag]"""
import copy, json, pathlib, secrets, subprocess, sys, uuid
sys.path.insert(0, str(pathlib.Path("~/.claude/skills/create-template-for-railway/scripts").expanduser()))
import rw  # noqa: E402
kind, keychain = sys.argv[1], sys.argv[2]
sys.argv = sys.argv[:1] + sys.argv[3:]  # repair/relay_template read argv[1] as the image tag
import repair, relay_template
MY_PROJECTS = "d10da65a-297f-4ba4-8cef-2fa9bb45fdef"
mod, pwsvc, name = (repair, repair.SERVICE, "Orca ADE") if kind == "solo" else (relay_template, relay_template.RELAY, "Orca ADE (w/ Relay)")
cfg = copy.deepcopy(mod.CONFIG); canvas = copy.deepcopy(mod.CANVAS)
text = json.dumps(cfg); ctext = json.dumps(canvas)
for old in list(cfg["services"]):
    new = str(uuid.uuid4()); text = text.replace(old, new); ctext = ctext.replace(old, new)
    if old == pwsvc: pwsvc = new
cfg, canvas = json.loads(text), json.loads(ctext)
tid = str(uuid.uuid4())
rw.gql("mutation($id: String!, $input: TemplateUpsertConfigInput!) { templateUpsertConfig(id: $id, input: $input) { id } }",
       {"id": tid, "input": {"name": f"DRAFT-{name}-1.4.315-{tid[:6]}", "workspaceId": mod.WORKSPACE,
                              "serializedConfig": cfg, "canvasConfig": canvas}}, internal=True)
print("DRAFT_TEMPLATE", tid)
password = secrets.token_urlsafe(15)
subprocess.run(["security", "add-generic-password", "-U", "-s", keychain, "-a", "owner", "-w", password], check=True)
got = rw.gql("query($id:String!){ template(id:$id){ serializedConfig } }", {"id": tid})["template"]["serializedConfig"]
for s in got["services"].values(): print(s["name"], s["source"])
got["services"][pwsvc]["variables"]["ORCA_PASSWORD"]["value"] = password
pid = rw.gql("mutation($i: TemplateDeployV2Input!){ templateDeployV2(input:$i){ projectId } }",
             {"i": {"templateId": tid, "workspaceId": MY_PROJECTS, "serializedConfig": got}})["templateDeployV2"]["projectId"]
rw.gql("mutation($id:String!,$n:String!){ projectUpdate(id:$id, input:{name:$n}){ id } }", {"id": pid, "n": f"orca-{kind}-upgrade-test-1.4.315"})
print("PROJECT", pid)
