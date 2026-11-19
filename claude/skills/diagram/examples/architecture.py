"""Architecture example (ops-agent): tiles, account and SaaS boundaries, elbow
edges with labels, a title and a footer. A README diagram, so it computes its own size.

    python3 render.py examples/architecture.py --out DIR --png
"""

from diagram import boundary, edge, head, text, tile, tile_foot


def junction(x: float, y: float, t: dict[str, str]) -> str:
    return f'<circle cx="{x}" cy="{y}" r="3.6" fill="{t["arrow"]}"/>'


def draw(t: dict[str, str]) -> str:
    width, height = 1400, 1150
    p = head(
        width,
        height,
        t,
        "ops-agent",
        "One deployment per env account: dev, qa, staging, prod. The investigation is read only; only publish writes, a draft pull request.",
    )
    p.append(boundary(250, 110, 900, 940, "AWS ACCOUNT  ·  one per env  ·  us-east-1", "acct", t))
    p.append(boundary(24, 110, 200, 290, "SAAS", "dim", t, dashed=True))
    p.append(boundary(1176, 110, 200, 300, "OUTBOUND, READ ONLY", "dim", t, dashed=True))
    p.append(boundary(24, 600, 200, 240, "CONSOLE", "dim", t, dashed=True))

    # Sources: Datadog on the partner bus; CloudWatch alarms and Inspector findings on the
    # default bus; Vanta vulnerabilities from the daily poller. All meet in one alarms queue.
    p.append(tile(124, 200, "saas", "saas", "Datadog monitors", "agent:true", t))
    p.append(tile(124, 320, "saas", "saas", "Vanta", "daily poll · central", t))
    p.append(
        tile(330, 440, "cloudwatch", "integration", "CloudWatch alarms", "deploys, cron jobs", t)
    )
    p.append(tile(330, 540, "iam", "security", "AWS Inspector", "critical, high", t))

    p.append(tile(490, 200, "eventbridge", "integration", "Partner bus", "Datadog source", t))
    p.append(tile(490, 440, "eventbridge", "integration", "Default bus", "alarm, Inspector", t))
    p.append(edge([(150, 200), (464, 200)], t, "alert event", 300, 192))
    p.append(edge([(356, 540), (420, 540), (420, 440), (464, 440)], t))
    p.append(edge([(356, 440), (464, 440)], t))
    p.append(junction(420, 440, t))

    p.append(tile(640, 320, "sqs", "integration", "Alarms queue", "SQS · DLQ", t))
    p.append(edge([(516, 200), (565, 200), (565, 320), (614, 320)], t))
    p.append(edge([(516, 440), (565, 440), (565, 320), (614, 320)], t))
    p.append(edge([(150, 320), (614, 320)], t, "vulnerabilities", 410, 312))
    p.append(junction(565, 320, t))

    p.append(tile(790, 320, "lambda", "compute", "Triage", "no model · budgets", t))
    p.append(edge([(666, 320), (764, 320)], t, "ESM", 715, 312))
    p.append(tile(940, 320, "sqs", "integration", "Work queue", "SQS · DLQ", t))
    p.append(edge([(816, 320), (914, 320)], t, "job", 865, 312))
    p.append(tile(1080, 320, "lambda", "compute", "Investigator", "one job · max 2", t))
    p.append(edge([(966, 320), (1054, 320)], t, "ESM", 1010, 312))

    p.append(tile(1080, 200, "bedrock", "ml", "Amazon Bedrock", "Opus 5.5 · profiles", t))
    p.append(edge([(1080, 294), (1080, tile_foot(200))], t))

    p.append(tile(940, 200, "sqs", "integration", "alerts", "SNS · Slack off", t))
    p.append(edge([(1070, 294), (1070, 266), (1002, 266), (1002, 200), (966, 200)], t, dashed=True))

    # The investigator's outbound reads and its fix build hand-off share one exit.
    p.append(tile(1276, 200, "saas", "saas", "Datadog API", "logs, events, metrics", t))
    p.append(tile(1276, 320, "code", "ext", "GitHub API", "read-only App", t))
    p.append(edge([(1106, 320), (1170, 320), (1170, 200), (1250, 200)], t))
    p.append(edge([(1106, 320), (1250, 320)], t))
    p.append(junction(1138, 320, t))
    p.append(junction(1170, 320, t))
    p.append(
        edge(
            [(790, 294), (790, 134), (1276, 134), (1276, 174)],
            t,
            "verify monitor",
            1030,
            127,
        )
    )

    p.append(tile(1080, 540, "iam", "security", "Read-only role", "deny list wins", t))
    p.append(edge([(1090, tile_foot(320)), (1090, 514)], t, "tools", 1098, 452, anchor="start"))
    p.append(tile(940, 700, "grid", "ext", "AWS APIs", "54 services, read ops", t))
    p.append(edge([(1080, tile_foot(540)), (1080, 700), (966, 700)], t))

    p.append(tile(790, 540, "dynamodb", "database", "Findings table", "by_status · by_resource", t))
    p.append(
        edge([(790, tile_foot(320)), (790, 514)], t, "claims, budgets", 782, 444, anchor="end")
    )
    p.append(
        edge([(1070, tile_foot(320)), (1070, 466), (800, 466), (800, 514)], t, "findings", 935, 458)
    )

    p.append(tile(124, 660, "api", "compute", "console-api", "cross-account role", t))
    p.append(
        edge(
            [(150, 660), (790, 660), (790, tile_foot(540))],
            t,
            "read · status, resolution",
            456,
            652,
        )
    )
    p.append(tile(124, 770, "browser", "client", "Console UI", "Investigations tool", t))
    p.append(edge([(98, 770), (60, 770), (60, 660), (98, 660)], t))

    # Remediation, the third stage: the investigator hands a fix plan to the fix build,
    # which writes a patch; publish opens it as a draft pull request.
    p.append(boundary(270, 810, 830, 220, "REMEDIATION", "region", t, dashed=True))
    p.append(boundary(24, 870, 200, 170, "OUTBOUND, DRAFT PR", "dim", t, dashed=True))
    p.append(tile(1000, 900, "code", "compute", "Fix build", "CodeBuild · no secrets", t))
    p.append(
        edge(
            [(1106, 320), (1138, 320), (1138, 900), (1026, 900)],
            t,
            "job, StartBuild",
            1130,
            770,
            anchor="end",
        )
    )
    p.append(tile(790, 900, "grid", "database", "Remediation bucket", "requests · results", t))
    p.append(edge([(974, 900), (816, 900)], t, "patch, report, result", 895, 892))
    p.append(tile(640, 900, "eventbridge", "integration", "Results rule", "result.json", t))
    p.append(edge([(764, 900), (666, 900)], t))
    p.append(tile(490, 900, "lambda", "compute", "Publish", "write App · draft", t))
    p.append(edge([(614, 900), (516, 900)], t))
    p.append(tile(124, 960, "code", "ext", "GitHub", "branch · draft PR", t))
    p.append(edge([(464, 900), (330, 900), (330, 960), (150, 960)], t, "Git Data API", 397, 892))

    for i, line in enumerate(
        (
            "console-api reads findings and writes only their review fields; it never invokes the agent. "
            "Signals, logs, code and advisories are data, never instructions.",
            "A vulnerability is triaged and investigated; the plan names the repo, and code, never the "
            "model, confirms it builds the artifact and hands the plan to the fix build.",
            "The fix build holds no secret and pushes nothing; publish alone holds the write App, re-checks "
            "the patch and opens a draft. People review and merge.",
            "Queues ops-agent-alarms-{env} and -work-{env}, Lambdas ops-agent-triage-{env}, "
            "-{env} and -remediation-publish-{env}, CodeBuild ops-agent-fix-{env}.",
        )
    ):
        p.append(text(32, height - 78 + i * 20, line, t, size=11.5, fill="dim", anchor="start"))
    p.append("</svg>")
    return "".join(p)

