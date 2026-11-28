# n8n-nodes-payintel

An [n8n](https://n8n.io) community node for **PayIntel AI**, the payment-operations assistant in this repository.
It lets any n8n workflow, or n8n's AI Agent, use PayIntel:

| Resource | Operation | What it does | PayIntel API |
| --- | --- | --- | --- |
| Knowledge Base | Ask | Answers a payments-operations question from runbooks, policies and incident reports, with cited sources. Declines questions outside the knowledge base. | `POST /ask` |
| Transaction | Classify | Classifies why a payment failed, with severity and next step. | `POST /classify` |
| Investigation | Start | Runs the AI investigation agent on a failed payment and returns its compliance-reviewed report. | `POST /investigations` |

All data in PayIntel is synthetic.

![PayIntel nodes in an n8n workflow: ask the knowledge base, then start an investigation](../../docs/n8n-workflow.png)

## Credentials

Create a **PayIntel API** credential in n8n:

- **Base URL:** where the PayIntel API runs, for example `http://127.0.0.1:8000` (prefer 127.0.0.1 over localhost: Node may try IPv6 `::1` first, while uvicorn listens on IPv4 only). If n8n runs in Docker and PayIntel on the
  same machine, use `http://host.docker.internal:8000`.
- **API Key** (optional): sent as `X-API-Key`, for when PayIntel sits behind a gateway that needs one.

The credential's **Test** button calls `GET /health`.

## Try it locally

```bash
# 1. Start the PayIntel API (from the repository root)
uv run python -m payintel_ai.rag.ingest          # once, builds the search indexes
uv run uvicorn payintel_ai.api:app --port 8000

# 2. In a second terminal: build the node and start n8n with it loaded
cd integrations/n8n-nodes-payintel
npm install
npm run dev                                       # n8n opens on http://localhost:5678
```

Demo workflow: **Manual Trigger → PayIntel (Knowledge Base: Ask)** with the question
"A payment failed with E1045. Can we resend it?", then **PayIntel (Investigation: Start)** with `TX1002`.

With n8n's **AI Agent** node, add PayIntel as a tool (`usableAsTool`), and the agent decides when to ask the knowledge base
or start an investigation.

## Design decisions

- **Declarative style.** Each operation is a mapping from node parameters to one HTTP call, so n8n handles requests,
  errors and looping over items. A programmatic node is only needed for multi-call logic.
- **Read and analysis only.** Approving a payment recall is deliberately not an operation. Write actions stay behind
  PayIntel's human approval, the same rule as its read-only MCP server
  ([decisions](../../docs/decisions.md), ADR 7 and 8). An investigation that wants to act returns
  `status: needs_approval`.
- **Safety stays in the service.** Prompt-injection blocking, PII redaction, output guards and semantic caching all run
  in PayIntel, so every client (API, MCP, n8n) gets the same protections.
- **Long timeout for investigations** (180 s), because the agent makes several model calls.

## Development

Scaffolded with n8n's official [`@n8n/node-cli`](https://www.npmjs.com/package/@n8n/node-cli) and checked with its linter.

```bash
npm run build      # compile TypeScript to dist/
npm run lint       # n8n community-node lint rules
npm run dev        # run n8n locally with this node, rebuilding on change
```

Files: `credentials/PayIntelApi.credentials.ts` (connection settings and test), `nodes/PayIntel/PayIntel.node.ts` (node
definition), `nodes/PayIntel/resources/*.ts` (one file per resource: operations, fields and HTTP routing).

Designed and reviewed by Rohan Gupta; implemented with AI-assisted development.

## License

MIT
