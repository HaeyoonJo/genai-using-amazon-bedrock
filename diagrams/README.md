# Diagrams / 다이어그램

**EN** — 19 interactive diagrams (architecture, workflow, sequence, data flow, lifecycle), one folder per module. Each is a standalone HTML page with light/dark themes; every component explains itself in English and Korean and cites the file and lines it comes from. GitHub does not render HTML, so open them from a local clone, or serve the folder: `python3 -m http.server 8081` from this directory.

**KO** — 모듈별 폴더에 인터랙티브 다이어그램 19개(아키텍처, 워크플로우, 시퀀스, 데이터플로우, 라이프사이클)가 있습니다. 각각 라이트/다크 테마를 지원하는 독립 HTML 페이지이며, 모든 구성 요소가 영어와 한국어로 설명되고 근거가 되는 파일과 줄 번호를 표시합니다. GitHub는 HTML을 렌더링하지 않으므로 로컬 클론에서 열거나, 이 디렉터리에서 `python3 -m http.server 8081`로 서비스하세요.

**Status / 상태** — Automated validation (schema, delivery, source-citation check) passed for all 19. No browser was available, so none was inspected visually. / 자동 검증(스키마, 산출, 소스 인용 확인)은 19개 모두 통과했습니다. 브라우저가 없어 화면으로 검토한 것은 없습니다.

| Module / 모듈 | Diagram / 다이어그램 | Type / 유형 | Answers / 답하는 질문 |
|---|---|---|---|
| overview | [repository-map](overview/repository-map.html) | architecture | How the nine modules, `util/` and AWS services relate / 9개 모듈, `util/`, AWS 서비스의 관계 |
| architecture_patterns | [converse-three-use-cases](architecture_patterns/converse-three-use-cases.html) | dataflow | One Converse path for summary, code, extraction / 요약, 코드, 추출이 쓰는 하나의 경로 |
| knowledgebases_and_rag | [managed-kb-creation](knowledgebases_and_rag/managed-kb-creation.html) | architecture | What notebook 01 provisions / 01번이 만드는 것 |
| knowledgebases_and_rag | [kb-query-modes-sequence](knowledgebases_and_rag/kb-query-modes-sequence.html) | sequence | Retrieve vs RAG vs agentic vs filter / 4가지 조회 방식 비교 |
| bedrock_data_automation | [bda-document-processing-dataflow](bedrock_data_automation/bda-document-processing-dataflow.html) | dataflow | Standard and custom output paths / 표준, 커스텀 출력 경로 |
| bedrock_data_automation | [bda-blueprint-workflow](bedrock_data_automation/bda-blueprint-workflow.html) | workflow | Lab 2 steps and failure branches / 2번 랩 단계와 실패 분기 |
| image_and_multimodal | [multimodal-embedding-search-dataflow](image_and_multimodal/multimodal-embedding-search-dataflow.html) | dataflow | Catalog to embeddings to search / 카탈로그에서 임베딩, 검색까지 |
| guardrails | [guardrail-request-sequence](guardrails/guardrail-request-sequence.html) | sequence | One guarded chat turn / 가드레일이 적용된 대화 한 턴 |
| guardrails | [guardrail-version-lifecycle](guardrails/guardrail-version-lifecycle.html) | lifecycle | DRAFT to numbered versions / DRAFT에서 번호 버전까지 |
| strands_agents | [strands-multi-agent-patterns](strands_agents/strands-multi-agent-patterns.html) | workflow | Agents-as-tools vs graph vs swarm / 세 멀티 에이전트 패턴 비교 |
| strands_agents | [restaurant-assistant-aws-services](strands_agents/restaurant-assistant-aws-services.html) | architecture | Lab 02 tools, KB, DynamoDB / 02번 랩의 도구, KB, DynamoDB |
| strands_agents | [mcp-tools-agent](strands_agents/mcp-tools-agent.html) | architecture | MCP over stdio and HTTP / stdio, HTTP 기반 MCP |
| agentcore | [agentcore-memory-dataflow](agentcore/agentcore-memory-dataflow.html) | dataflow | How memory is saved and recalled (lab 2) / 메모리 저장과 회상 |
| agentcore | [gateway-identity-auth-sequence](agentcore/gateway-identity-auth-sequence.html) | sequence | Token to tool call (lab 3) / 토큰에서 도구 호출까지 |
| agentcore | [runtime-deploy-and-observability](agentcore/runtime-deploy-and-observability.html) | workflow | Deploy, trace, evaluate (labs 4-5) / 배포, 추적, 평가 |
| agentcore | [policy-engine-enforcement-sequence](agentcore/policy-engine-enforcement-sequence.html) | sequence | Default-deny to allow (lab 7) / 기본 거부에서 허용까지 |
| speech_to_speech | [nova-sonic-voice-app](speech_to_speech/nova-sonic-voice-app.html) | architecture | Client, server, Sonic, integrations / 클라이언트, 서버, Sonic, 통합 |
| speech_to_speech | [nova-sonic-event-flow](speech_to_speech/nova-sonic-event-flow.html) | sequence | Session events, barge-in, tool use / 세션 이벤트, 끼어들기, 도구 사용 |
| cleanup | [cleanup-order](cleanup/cleanup-order.html) | workflow | What the cleanup notebook deletes, in order / 정리 노트북의 삭제 순서 |

## Source and receipts / 소스와 영수증

**EN** — `src/` in each folder holds the editable diagram JSON. The `*.finalize*.json`, `*.delivery.json` and `*.browser-check.json` files beside each page are verification receipts; they are regenerable and need not be committed.

**KO** — 각 폴더의 `src/`에 편집 가능한 다이어그램 JSON이 있습니다. 페이지 옆의 `*.finalize*.json`, `*.delivery.json`, `*.browser-check.json`은 검증 영수증으로, 다시 만들 수 있으므로 커밋하지 않아도 됩니다.
