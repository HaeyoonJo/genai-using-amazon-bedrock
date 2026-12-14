# genai-using-amazon-bedrock

Hands-on notebooks for building generative-AI applications on **Amazon Bedrock**: text and code
generation, RAG over your own documents, document and image understanding, guardrails, multimodal
search, real-time voice conversation, and production agents built with Strands Agents and Amazon
Bedrock AgentCore.

25 notebooks across 9 modules. Each module stands on its own, so you can start wherever you like.

**Where this comes from.** The material is AWS workshop content (the PACE bootcamp labs for
generative AI on Amazon Bedrock), licensed [MIT-0](LICENSE), © Amazon.com, Inc. This repository is
my own working copy of the labs — the version I ran, with four notebooks left holding the output of
an actual run. [`VERSION`](VERSION) records the upstream commit the content was taken from.

---

## What's in here

| Module | Notebooks | What it covers |
|---|---|---|
| [`architecture_patterns/`](architecture_patterns/) | 1 | Summarization, code generation and entity extraction through the unified Bedrock **Converse API**, comparing Amazon Nova models |
| [`knowledgebases_and_rag/`](knowledgebases_and_rag/) | 2 | Build a **managed Bedrock Knowledge Base** over Amazon shareholder letters, then query it three ways: `Retrieve`, `Retrieve` + `Converse` RAG, and `AgenticRetrieveStream` |
| [`bedrock_data_automation/`](bedrock_data_automation/) | 2 | **Bedrock Data Automation**: standard output (granularity, bounding boxes, generative fields) and custom output driven by blueprints |
| [`image_and_multimodal/`](image_and_multimodal/) | 1 | Generate a synthetic product catalog, then embed and search it with **Nova 2 Multimodal Embeddings** — text→image and multilingual queries (image→image search is left as an end-of-notebook challenge) |
| [`guardrails/`](guardrails/) | 1 | **Bedrock Guardrails** with the Strands SDK: content filters, PII redaction, guardrail versioning, session management |
| [`strands_agents/`](strands_agents/) | 7 | **Strands Agents** from a first agent to multi-agent systems: AWS service tools, MCP tools, agents-as-tools, graphs, swarms |
| [`agentcore/`](agentcore/) | 7 | **Bedrock AgentCore** end to end: prototype → Memory → Gateway + Identity → Runtime with observability → Evaluations → Streamlit frontend, plus an optional Cedar **Policy** lab |
| [`speech_to_speech/`](speech_to_speech/) | 3 | **Amazon Nova 2 Sonic**: the console playground, a bidirectional-streaming voice app (Python WebSocket server + React client), and MCP / Strands integration patterns |
| [`cleanup/`](cleanup/) | 1 | Delete everything the labs created |

### Models used

Amazon Nova Micro / Lite / Pro for text, Nova 2 Multimodal Embeddings and Amazon Titan Text
Embeddings v2 for vectors, Nova 2 Sonic for speech-to-speech, Anthropic Claude Sonnet for the agent
labs, and Stability AI Stable Image Core for image generation.
[`util/model_constants.py`](util/model_constants.py) is the catalogue the notebooks share;
[`util/model_selector.py`](util/model_selector.py) turns it into an in-notebook picker widget.

### Diagrams

Nineteen interactive diagrams traced from this repository's source (architecture, workflow,
sequence, data flow and lifecycle), one folder per module under [`diagrams/`](diagrams/). Each is a
standalone HTML page with light and dark themes; every component carries an explanation in English
and Korean and cites the file and lines it comes from. The full list, with the question each one
answers, is in [`diagrams/README.md`](diagrams/README.md).

| Start with | What it answers |
|---|---|
| [Repository map](diagrams/overview/repository-map.html) | How the nine independent modules, `util/` and the AWS services relate |
| [Voice app architecture](diagrams/speech_to_speech/nova-sonic-voice-app.html) | Client, WebSocket server, Nova 2 Sonic and the tool integrations |
| [Multi-agent patterns](diagrams/strands_agents/strands-multi-agent-patterns.html) | Agents-as-tools vs graph vs swarm |
| [Gateway auth sequence](diagrams/agentcore/gateway-identity-auth-sequence.html) | From a Cognito token to a Lambda tool call |

GitHub does not render HTML in its web view, so open them from a local clone.

---

## Prerequisites

- An AWS account with Amazon Bedrock access, and **model access enabled** for the Amazon Nova
  family, Amazon Titan embeddings, Anthropic Claude, and Stability AI. Model access is per account
  and per region, and requesting it is the step people most often forget.
- **Region.** The notebooks assume `us-east-1`. One exception: the image-generation step in
  `image_and_multimodal/` calls `us-west-2`, where the Stability models are offered.
- **Python 3.13** with Jupyter. The notebooks were written for SageMaker Studio (SageMaker
  Distribution 2.1) but run anywhere that has AWS credentials — these were last executed in a local
  virtual environment.
- Credentials from the ambient role or profile. Nothing in these notebooks asks you to paste an
  access key, and nothing should.
- Node.js and **Google Chrome**, for the `speech_to_speech` React client only.
- Outbound internet for three labs: `bedrock_data_automation` lab 1 downloads a Treasury statement,
  the AgentCore and Strands search tools call DuckDuckGo, and `strands_agents/03` fetches the AWS
  Documentation MCP server with `uvx` — `uv` comes from `requirements.txt`, but the first run can
  take up to two minutes while it downloads and caches the server.

```bash
git clone https://github.com/HaeyoonJo/genai-using-amazon-bedrock.git
cd genai-using-amazon-bedrock
pip install -r requirements.txt
aws sts get-caller-identity   # confirm you are in the account and region you think you are
```

A few notebooks install extra packages in their own first cell. `agentcore/requirements-agent.txt`
is **not** for your machine — it is the pinned dependency set that AgentCore Runtime installs into
the deployed agent image in lab 4.

---

## Running order

Modules are independent of one another. Inside a module, run the notebooks in numerical order: the
later ones generally use resources and saved ids the earlier ones created.

**Start the kernel in the module's own directory, not at the repository root.** The notebooks reach
the shared helpers with `sys.path.append('../')`, so `from util.model_selector import ...` fails with
a plain `ModuleNotFoundError` if the working directory is one level off.

### `architecture_patterns/` — the place to start

[`01_text_and_code_generation_w_bedrock.ipynb`](architecture_patterns/01_text_and_code_generation_w_bedrock.ipynb)
is self-contained and needs no infrastructure: three use cases (summarization, Python and SQL
generation, entity extraction from the sample emails in `emails/`) through one API.

### `knowledgebases_and_rag/`

1. [`01_create_managed_knowledge_base.ipynb`](knowledgebases_and_rag/01_create_managed_knowledge_base.ipynb)
   — creates an S3 bucket, uploads the shareholder-letter PDFs with `.metadata.json` sidecars,
   creates a managed knowledge base, runs an ingestion job, and explains when you would instead run
   your own vector store (OpenSearch Serverless, S3 Vectors).
2. [`02_query_knowledge_base.ipynb`](knowledgebases_and_rag/02_query_knowledge_base.ipynb) — queries
   it with `Retrieve`, with hand-built RAG (`Retrieve` + `Converse`, with citations), and with
   agentic retrieval, then adds metadata filtering. Note that `RetrieveAndGenerate` — the one-call
   RAG API from older material — is not available for managed knowledge bases; sections 2 and 3 are
   its replacement.

### `bedrock_data_automation/`

Lab 1 covers standard output, first on the sample bank statement in `data/documents/`, then on a
multi-page Monthly Treasury Statement it downloads from treasury.gov — so that lab needs outbound
internet, not just AWS access. Lab 2 moves to custom output: your own blueprints, the pre-built
catalog blueprints, multi-blueprint projects that classify a document before extracting from it, and
document splitting across the insurance claims pack. The blueprint JSON in
[`data/blueprints/`](bedrock_data_automation/data/blueprints/) is reusable on its own.

### `strands_agents/`

| Notebook | Pattern |
|---|---|
| [`01-first-agent`](strands_agents/01-first-agent/01-first-agent.ipynb) | A first agent, custom tools, log levels, model providers, then a Streamlit RecipeBot |
| [`02-connecting-with-aws-services`](strands_agents/02-connecting-with-aws-services/connecting-with-aws-services.ipynb) | A restaurant assistant over a Knowledge Base and DynamoDB, with `create_booking` / `get_booking_details` / `delete_booking` tools |
| [`03-using-mcp-tools`](strands_agents/03-using-mcp-tools/mcp-agent.ipynb) | MCP tools over stdio, using the AWS Documentation MCP server |
| [`04-agent-as-tool`](strands_agents/04-agent-as-tool/agent-as-tools.ipynb) | Specialist agents exposed as tools to an orchestrator — plus [an interleaved-thinking variant](strands_agents/04-agent-as-tool/agents-as-tools-interleaved.ipynb) |
| [`05-graph-agent`](strands_agents/05-graph-agent/graph.ipynb) | Explicit agent graphs: nodes, edges, conditional branching, parallel fan-out |
| [`06-swarm-agent`](strands_agents/06-swarm-agent/swarm.ipynb) | Swarms with autonomous hand-off, and when a swarm beats a graph |

Lab 02 provisions its own prerequisites with
[`deploy_prereqs.sh`](strands_agents/02-connecting-with-aws-services/deploy_prereqs.sh) (a knowledge
base over the restaurant `.docx` files, and a DynamoDB bookings table) and tears them down with
`cleanup.sh`. Run those two, not the console.

### `agentcore/`

One customer-support agent carried from prototype to production across seven labs — see
[`SETUP.md`](agentcore/SETUP.md) and the per-lab architecture diagrams in
[`agentcore/images/`](agentcore/images/).

| Lab | Step |
|---|---|
| [1](agentcore/lab-01-create-an-agent.ipynb) | A local Strands prototype with its own tools |
| [2](agentcore/lab-02-agentcore-memory.ipynb) | AgentCore **Memory**: short-term context, long-term semantic memory, Strands hooks |
| [3](agentcore/lab-03-agentcore-gateway.ipynb) | AgentCore **Gateway** + **Identity**: turn a Lambda function into MCP tools shared across agents |
| [4](agentcore/lab-04-agentcore-runtime.ipynb) | AgentCore **Runtime** and **Observability**: deploy, invoke, trace |
| [5](agentcore/lab-05-agentcore-evals.ipynb) | **Evaluations**: online sampling and quality metrics on the deployed agent |
| [6](agentcore/lab-06-frontend.ipynb) | A Streamlit chat frontend with Cognito sign-in ([`lab_helpers/lab5_frontend/`](agentcore/lab_helpers/lab5_frontend/)) |
| [7](agentcore/lab-07-agentcore-policy.ipynb) | Optional: **Policy** — Cedar policies that gate tool access at the Gateway, default-deny |

Two things the lab narrative glosses over, both visible in the code. The `web_search` tool is a
local Python function in labs 1 and 2, and from lab 3 the *same* function runs in the Lambda behind
the Gateway — that hand-off is the point of lab 3, not an incidental detail. And the agent deployed
in lab 4 is assembled from three local tools plus Memory hooks, with **no** Gateway tools at all, so
warranty lookup and web search stay on the notebook path rather than moving to production with it.

You can read that for yourself without running anything: lab 4 writes its entrypoint with
`%%writefile`, and both the result ([`lab_helpers/lab4_runtime.py`](agentcore/lab_helpers/lab4_runtime.py))
and the image the toolkit generates ([`Dockerfile`](agentcore/Dockerfile)) are committed here. The
Dockerfile is the clearest evidence for how observability works — its command is
`opentelemetry-instrument python -m lab_helpers.lab4_runtime`, so the agent is instrumented by the
container, not by anything in the agent code.

### `speech_to_speech/`

The three notebooks are the walkthrough, not the program: they contain no code cells at all. The
code is [`python-server/`](speech_to_speech/python-server/), a WebSocket bridge to the Nova Sonic
bidirectional-streaming API, and [`react-client/`](speech_to_speech/react-client/). Lab 1 has you
run `python server.py` in one terminal and `npm ci && npm start` in the other, in Chrome. Lab 0
needs only the AWS console. Lab 2's MCP and Strands integrations live in
[`python-server/integration/`](speech_to_speech/python-server/integration/).

---

## What a plain clone cannot run

Worth knowing before you spend time on it:

- **AgentCore labs 3–7** expect infrastructure that is **not in this repository** — Lambda functions
  (warranty check, web search), DynamoDB tables, a Cognito user pool, SSM parameters and several IAM
  roles, deployed by a workshop CloudFormation stack that Workshop Studio provisions with the event.
  [`agentcore/SETUP.md`](agentcore/SETUP.md) lists exactly what it provides. A "Parameter not found"
  error in lab 3 means it is absent. Labs 1 and 2 run without it, and
  [`agentcore/prerequisite/`](agentcore/prerequisite/) holds the Lambda source the stack deploys, so
  the gap is the template, not the code.
- **The frontend labs** (`agentcore` lab 6, `strands_agents` lab 01's Streamlit demo) need a
  reachable port, which is why they are written for SageMaker Studio.
- **Model access** differs by region and account, and Stability AI in particular may need a
  Marketplace subscription that some accounts do not allow.

## Shared code

| Path | What it is |
|---|---|
| [`util/model_constants.py`](util/model_constants.py), [`model_selector.py`](util/model_selector.py) | The model catalogue (ids, use cases, context limits) and an ipywidgets picker. Defaults: Nova Lite for text, Nova Pro for reasoning, Titan Embeddings v2 |
| [`util/tagging.py`](util/tagging.py) | The one tag every lab resource carries: `app=pace_bootcamp`. The cleanup notebook finds resources by it, so creating something untagged means cleaning it up by hand |
| [`util/waiting.py`](util/waiting.py), [`strands_retry.py`](util/strands_retry.py) | Interactive polling, and retry on Bedrock throttling |
| [`agentcore/lab_helpers/`](agentcore/lab_helpers/), [`agentcore/scripts/`](agentcore/scripts/) | Agent, memory, gateway, runtime and Cognito helpers, plus the Streamlit app |
| [`bedrock_data_automation/utils/helper_functions.py`](bedrock_data_automation/utils/helper_functions.py) | Viewers for BDA output — bounding boxes, tables, figures |
| [`cleanup/cleanup_tagged_resources.py`](cleanup/cleanup_tagged_resources.py) | The tag-driven deleter |

---

## Cleaning up

**These labs create real, billable resources**: knowledge bases, AgentCore Memory, Gateways and
Runtimes, ECR images, S3 buckets, Cognito user pools, CodeBuild projects, Secrets Manager secrets
and CloudWatch log groups. Stored bytes — ECR images, S3 objects, logs — go on costing you while
they sit unused. The knowledge-base notebook makes the sharper version of this point about
*self-managed* vector stores, which is one reason it uses a managed one: an idle OpenSearch
Serverless collection bills per OCU-hour even with no queries against it.

Run [`cleanup/01_cleanup.ipynb`](cleanup/01_cleanup.ipynb) when you are finished, and read
[`CLEANUP_GUIDE.md`](cleanup/CLEANUP_GUIDE.md) first — it says what the notebook deletes, in what
order, what it skips when a module was never run, and what it deliberately leaves alone. It is
irreversible. Afterwards, look at the console yourself: the sweep is tag-driven, so anything created
outside a lab, or with a different tag, survives it.

## A note on what the saved notebook outputs contain

**20 of the 25 notebooks ship the output of a real run.** Only `cleanup/01`, the three
`speech_to_speech` walkthroughs (which have no code cells) and `strands_agents/04`'s interleaved
variant are clean. The output is often part of what the notebook teaches — a BDA extraction or a
retrieval score means little described in prose — but it was captured wholesale, not curated.

Nine of them print the 12-digit AWS **account ID** of the account I ran them in, 271 times in total,
in IAM and Bedrock ARNs, S3 URIs and the generated bucket names that embed it. That was a temporary
hands-on account, torn down at the end of the session, so the account, the buckets, the knowledge
base and the roles those strings name no longer exist.

One output goes further, and this is the part worth taking seriously:
**`agentcore/lab-04-agentcore-runtime.ipynb` captured an Amazon Cognito access token**, along with
the user pool and app client ids it was issued for. An account ID is an identifier; a token is a
credential, and the distinction matters. Cognito access tokens live one hour, so this one expired on
the day it was committed (2026-12-09) — treat it as revoked regardless, because an expired token in
public history is still a credential that was published.

Two things made it possible, both easy to fix:

- Nothing strips notebook output before a commit.
- The `.gitignore` rules for generated AgentCore files (`/agentcore/Dockerfile`,
  `.dockerignore`, `customer_support_agent.py`, `agent_runtime.py`) and for Lambda packaging
  artifacts are **commented out** rather than active, so generated files are committed too. Other
  run artifacts came along with them: `agentcore/knowledge_base_data/` (six guides lab 1 downloads
  from the workshop bucket), the Treasury PDF under `bedrock_data_automation/data/documents/`, and
  `strands_agents/04-agent-as-tool/hiking_boots_recommendations.md`, which an agent wrote.

Before the next push:

```bash
# clear output from every notebook
jupyter nbconvert --clear-output --inplace **/*.ipynb

# or install a filter so it never happens again
pip install nbstripout && nbstripout --install --attributes .gitattributes
```

Do not carry this habit into a repository whose infrastructure outlives the session. Identifiers are
not secrets, but while the resources behind them are alive they tell an attacker exactly where to
aim — and git history keeps both the identifiers and anything that leaked beside them long after you
would like to have taken them back.

## License

[MIT No Attribution (MIT-0)](LICENSE), © Amazon.com, Inc. or its affiliates, as the upstream AWS
workshop content. The sample documents, images and data under each module come from that content.
