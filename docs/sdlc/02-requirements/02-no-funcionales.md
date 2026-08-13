# Requirements — No funcionales (RNF)

| ID | Descripción | Criterio |
|----|-------------|----------|
| RNF-001 | Timeout de carga de página ≤ 30s | Playwright networkidle |
| RNF-002 | Tiempo máximo de búsqueda sincrónica ≤ 60s | Gateway timeout |
| RNF-003 | Los scrapers deben funcionar headless y con navegador visible | Configurable por env |
| RNF-004 | Los adapters de DB deben ser intercambiables sin cambiar código | Vía puerto (interface) |
| RNF-005 | El sistema debe ejecutarse en Linux sin Docker (actual) | nativo |
| RNF-006 | Perfiles de navegador persistentes en disco para sesiones | user_data_dir |
