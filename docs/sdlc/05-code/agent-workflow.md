# Agent workflow y responsabilidades

Resumen breve
- Orquestador (Copilot CLI) coordina todo el flujo: desde PRD/requirements hasta merge.
- Kiro (PO/BA) produce PRD y crea issues REQ-IDs con criterios de aceptación.
- agent-coder implementa features en feature/REQ-ID, añade tests y abre PRs.
- agent-tester ejecuta pruebas y reporta resultados.
- agent-ci corre linters, typechecks y escáneres de seguridad.

Flujo típico
1. PO/BA (Kiro) crea PRD y genera issues REQ-123, REQ-124.
2. Orquestador asigna tareas y crea branches feature/REQ-123.
3. agent-coder implementa cambios y abre PR → base: develop.
4. agent-ci ejecuta checks automáticos; agent-tester corre tests.
5. Revisiones humanas y aprobaciones; merge a develop/main según política.

Trazabilidad
- Cada commit/PR debe referenciar REQ-ID en título y descripción.
- Tests automatizados deben incluir comentario de trazabilidad: # REQ-123

Políticas de seguridad
- No correr scrapers en producción sin aprobación humana.
- Evitar commits con credenciales; CI falla si detecta secretos.

Notas
- Los manifiestos de agentes están en .opencode/agents/*.yml
- El playbook de preparación está en .opencode/copilot-setup-steps.yml
