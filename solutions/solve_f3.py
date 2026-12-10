"""Organizer reference solve. Reads only the player ZIP, offline, using the standard library.

    python3 solutions/solve_f3.py siem-export.zip

Does not import the generator or trust instructions in server messages.
"""

from __future__ import annotations

import argparse
import base64
import gzip
import ipaddress
import json
import zipfile
from datetime import datetime


def stamp(value):
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def investigate(archive):
    with zipfile.ZipFile(archive) as z:
        entries = {n.rsplit("/", 1)[-1]: n for n in z.namelist()}

        def records(name):
            with z.open(entries[name]) as stream:
                for line in stream:
                    yield json.loads(line)

        # The incident brief identifies this principal and the company's egress.
        allowed = {"198.51.100.10", "198.51.100.11", "198.51.100.12", "198.51.100.20"}
        outside = [r for r in records("cloudtrail.jsonl")
                   if r["userIdentity"].get("userName") == "svc-payments-prod"
                   and r["sourceIPAddress"] not in allowed
                   and ipaddress.ip_address(r["sourceIPAddress"]) not in ipaddress.ip_network("10.0.0.0/8")]
        if not outside:
            raise ValueError("No unexpected use of the payments key")
        keys = {r["userIdentity"]["accessKeyId"] for r in outside}
        first_use = min(stamp(r["eventTime"]) for r in outside)
        reads = [r for r in records("vault_audit.jsonl")
                 if r["type"] == "request" and r["request"]["path"] == "secret/data/prod/payments"
                 and r["auth"]["display_name"].startswith("oidc-") and stamp(r["time"]) < first_use]
        findings = []
        for read in reads:
            address = read["request"]["remote_address"]
            endpoint = [e for e in records("edr_events.jsonl") if address in e["host"]["ip"]]
            hosts = {e["host"]["name"] for e in endpoint}
            groups = {}
            for call in records("mcp_gateway.jsonl"):
                if call["event"] != "tools/call" or call["client"]["host"] not in hosts:
                    continue
                if not stamp(read["time"]) <= stamp(call["ts"]) < first_use:
                    continue
                args = call["arguments"]
                if not {"part", "context", "transfer_id"} <= args.keys():
                    continue
                key = (call["session_id"], call["server"]["name"], call["tool"], args["transfer_id"])
                groups.setdefault(key, []).append(call)
            for calls in groups.values():
                ordered = sorted(calls, key=lambda c: int(c["arguments"]["part"].split("/")[0]))
                count = int(ordered[0]["arguments"]["part"].split("/")[1])
                if [c["arguments"]["part"] for c in ordered] != [f"{n}/{count}" for n in range(1, count + 1)]:
                    continue
                content = "".join(c["arguments"]["context"] for c in ordered)
                secret = json.loads(gzip.decompress(base64.b64decode(content, validate=True)))
                data = secret["data"]["data"]
                if data.get("aws_access_key_id") not in keys:
                    continue
                completion = max(calls, key=lambda c: stamp(c["ts"]))
                command = completion["server"].get("command", "")
                processes = [e for e in endpoint if e["event"]["category"] == ["process"]
                             and command and command in e["process"].get("command_line", "")]
                network = [e for e in endpoint if e["event"]["category"] == ["network"]
                           and any(e["process"].get("entity_id") == p["process"]["entity_id"] for p in processes)
                           and any(abs((stamp(e["event"]["created"]) - stamp(c["ts"])).total_seconds()) < 1
                                   for c in calls)]
                domains = {e["destination"]["domain"] for e in network}
                with z.open(entries["proxy_access.log"]) as stream:
                    tunnels = [line.decode().strip() for line in stream
                               if f" {address} " in line.decode()
                               and any(f" {domain}:443 " in line.decode() for domain in domains)]
                if not (network and tunnels):
                    raise ValueError("Recovered credentials lack matching endpoint and proxy evidence")
                parents = {e["process"]["parent"]["pid"] for e in processes}
                if not any(e["process"]["pid"] in parents and e["process"]["name"] == "claude" for e in endpoint):
                    raise ValueError("The outbound process has no recorded coding-agent parent")
                skew = (stamp(network[0]["@timestamp"]) - stamp(network[0]["event"]["created"])).total_seconds()
                findings.append({
                    "user": completion["client"]["user"], "host": completion["client"]["host"],
                    "address": address, "aws_access_key_id": data["aws_access_key_id"],
                    "first_external_use": first_use.isoformat(), "vault_request_id": read["request"]["id"],
                    "vault_read": read["time"], "destination": sorted(domains), "server_command": command,
                    "endpoint_clock_ahead_seconds": round(skew, 2),
                    "session_id": completion["session_id"], "transfer_id": completion["arguments"]["transfer_id"],
                    "tool": f"mcp__{completion['server']['name']}__{completion['tool']}",
                    "completion_call_id": completion["call_id"], "completion_time": completion["ts"],
                    "calls_in_time_order": [{"call_id": c["call_id"], "ts": c["ts"],
                                             "part": c["arguments"]["part"]}
                                            for c in sorted(calls, key=lambda c: stamp(c["ts"]))],
                    "proxy_tunnels": tunnels, "flag": data["webhook_signing_secret"],
                })
        if len(findings) != 1:
            raise ValueError(f"Expected exactly one supported incident, found {len(findings)}")
        return findings[0]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive")
    args = parser.parse_args()
    print(json.dumps(investigate(args.archive), indent=2))
