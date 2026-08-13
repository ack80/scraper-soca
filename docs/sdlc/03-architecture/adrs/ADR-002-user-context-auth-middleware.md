# ADR-002: UserContext + AuthMiddleware

**Estado:** Pendiente de implementación  
**Fecha:** 2026-07-22  
**Decisores:** @rujanad  

## Contexto
La API expone endpoints que deben ser accesibles solo por usuarios autorizados. Se necesita inyectar rol y permisos en cada request.

## Decisión
- **AuthMiddleware** como dependencia FastAPI: verifica token JWT en header `Authorization`, extrae `user_id` y `role`.
- **UserContext** como dependencia inyectable: dataclass con `user_id`, `role`, `permissions`; se propaga vía `request.state` o variable de contexto.
- Los endpoints declaran `CurrentUser = Annotated[UserContext, Depends(get_current_user)]`.
- Sin persistencia inicial: los usuarios se definen en `.env` o archivo YAML estático.

## Consecuencias
- Positivas: control de acceso granular sin acoplar a un proveedor de auth específico.
- Negativas: sin integración con OAuth2/OIDC real por ahora; migración futura requerirá cambiar solo el middleware.
