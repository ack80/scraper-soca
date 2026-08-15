# Roadmap para construir agentes (MVP → 3 releases)

Objetivo: desplegar un conjunto de agentes que automatizan PRD → implementación → pruebas → CI.

Sprint 0 (setup, 1 week)
- Añadir manifiestos básicos (.opencode/agents/) — DONE
- Hooks y CI guardrails (.githooks, workflows) — DONE
- Documentación inicial y CONTRIBUTING.md — DONE

Sprint 1 (MVP agents, 2 weeks)
- Orquestador: coordinar issues y asignar agentes
- Kiro (PO/BA): plantillas PRD, crear issues REQ-
- agent-coder: branch + apply changes + PR
- agent-ci: ejecutar ruff/mypy/pytest
Deliverable: flujo end-to-end demo con un requisito simple.

Sprint 2 (tests & quality, 2 weeks)
- agent-tester: integrar reportes, coverage
- Mejorar CI: security scans, secret-detection
- Add PR templates and requirement traceability
Deliverable: PRs bloqueados hasta pasar checks.

Sprint 3 (scale & specialization, 3 weeks)
- Agentes especializados: refactorer, devops (deploy playbooks), architect
- Add scheduling, background agents (fleet)
- Improve observability and logs for agent runs
Deliverable: multi-agent orchestration runbook + SLAs for agent tasks.

Futuro (post-MVP)
- Integración con external tools (Jira, Confluence)
- Human-in-loop UIs for approvals
- Cost/usage monitoring for agent compute

Próximos pasos inmediatos
1. Revisar manifiestos y roadmap. 2. Ajustar alcance Sprint 1. 3. Crear tickets REQ-000 para demo.
