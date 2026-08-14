# Contributing

Gracias por contribuir. Lee esto antes de abrir PRs.

Hooks locales
- Este repositorio incluye un hook local para prevenir que herramientas o automatizaciones añadan
  automáticamente la línea "Co-authored-by: Copilot" en mensajes de commit.
- Para activar los hooks locales ejecuta:

  git config core.hooksPath .githooks

- Si por alguna razón necesitas preservar la coautoría de Copilot en un commit, exporta:

  export KEEP_COPILOT_COAUTHOR=1

  y luego haz tu commit normalmente.

Instalación rápida (recomendada)
- Ejecuta el script de configuración de desarrollo que prepara hooks y el entorno mínimo:

  ./scripts/setup-dev.sh

Política de commites
- Añade tests para cambios funcionales.
- Sigue el estilo del proyecto (Black line-length=100, Ruff, mypy).
- No incluyas credenciales en los commits.

CI
- El repositorio tiene un workflow que bloquea PRs/pushes que contienen "Co-authored-by: Copilot" en los mensajes de commit.

Si tienes dudas, abre un issue o contacta al mantenedor del repositorio.
