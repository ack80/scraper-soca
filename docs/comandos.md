git rm --ignore-unmatch 

uv run python main.py --mode worldclass --no-headless --log-dir logs --output-dir output

uv run python main.py --mode worldclass --no-headless --timing-factor 0.7 --output-dir output/smoke --log-dir logs/smoke


Aquí tienes el texto de las opciones desplegables de ambos combo box:


Worldclass
### 1. Estado de Contrato (Primera imagen)
* CASH
* PROCE
* CERO
* GASTO LEGAL
* SEPARACION
* PEDDING

### 2. Sede (Segunda imagen)
* WC - Santo domingo
* WC- - Guayaquil
* WCG - GUAYAQUIL
* WN - worldclass norte
* OCN - NASELLORIL
* WCS - OCT HOTELS
* WCQ - Los cuates
* WCU - RESTAURANTE

Discovery
### 1. Estado de Contrato (Primera imagen)
* CASH
* PROCE
* CERO
* GASTO LEGAL
* SEPARACION
* PEDDING

### 2. Sede (Segunda imagen)
* DC - Moreria
* PR - PRUEBA
* PPR - RAPIVISA

## Santo Domingo
uv run python main.py --mode worldclass --sede "WC - Santo domingo" --estado CASH --csv --check-server
uv run python main.py --mode worldclass --sede "WC - Santo domingo" --estado PROCE --csv --check-server
uv run python main.py --mode worldclass --sede "WC - Santo domingo" --estado CERO --csv --check-server
uv run python main.py --mode worldclass --sede "WC - Santo domingo" --estado "GASTO LEGAL" --csv --check-server --timing-factor 0.8
uv run python main.py --mode worldclass --sede "WC - Santo domingo" --estado PEDDING --csv --check-server

## Guayaquil 

uv run python main.py --mode worldclass --sede "WCG - GUAYAQUIL" --estado "GASTO LEGAL" --csv --check-server --timing-factor 0.8
uv run python main.py --mode worldclass --sede "WCG - GUAYAQUIL" --estado CASH --csv --check-server --timing-factor 0.8 --resume
uv run python main.py --mode worldclass --sede "WCG - GUAYAQUIL" --estado SEPARACION --csv --check-server --timing-factor 0.8


uv run python main.py --mode discovery --sede "PPR - RAPIVISA" --estado CERO --csv --check-server --timing-factor 0.8



## Naseyoril
uv run python main.py --mode worldclass --sede "OCN - NASELLORIL" --estado  --csv --check-server --timing-factor 0.8

## OCT - Hoteles
uv run python main.py --mode worldclass --sede "WCS - OCT HOTELS" --estado CASH  --csv --check-server --timing-factor 0.8

uv run python scripts/recover_failed.py \
  --log logs/discovery/errors.log \
  --mode discovery \
  --output-dir output/discovery \
  --log-dir logs/discovery \
  --estado CASH \
  --sede "DC - MORERIA"

  
uv run python scripts/debug_contract.py \
  --url https://discovery.systemsoca.com/vercontrato/87 \
  --estado CASH --sede "DC - MORERIA"

uv run python scripts/debug_contract.py \
  --url https://discovery.systemsoca.com/vercontrato/93 \
  --estado CASH --sede "DC - MORERIA"

  
uv run python scripts/reprocess_empty.py
uv run python scripts/reprocess_empty.py --output-dir output/worldclass --mode worldclass

# procesa ambos sitios (default)
uv run python scripts/reprocess_empty.py

# solo worldclass
uv run python scripts/reprocess_empty.py --mode worldclass

# solo discovery
uv run python scripts/reprocess_empty.py --mode discovery

# incluyendo comentarios vacíos
uv run python scripts/reprocess_empty.py --fields "Nombre_Titular,Apellido_Titular,Cedula_Titular,Comentario"

# ver qué haría sin tocar nada
uv run python scripts/reprocess_empty.py --dry-run


# Con fechas explícitas
uv run python main.py --mode worldclass --sede "WCG - GUAYAQUIL" --estado CASH --csv \
  --fecha-inicio 2015-01-01 --fecha-fin 2025-07-31

# Sin fechas — usa las del schema (.env)
uv run python main.py --mode worldclass --csv


# Refrescar datos de contratos que ya están en el archivo
uv run python main.py --mode worldclass --estado CASH --fecha-inicio 2025-01-01 --fecha-fin 2025-06-30 \
  --update-file contratos_worldclass_wcg-guayaquil_cash_20260709.csv --csv

# Añadir contratos nuevos a un archivo existente (ignora los que ya están)
uv run python main.py --mode worldclass --estado CASH --fecha-inicio 2020-01-01 --fecha-fin 2022-12-31 \
  --add-file contratos_worldclass_wcg-guayaquil_cash_20260709.csv --csv

# Eliminar contratos de un rango del archivo
uv run python main.py --mode worldclass \
  --fecha-inicio 2023-01-01 --fecha-fin 2023-12-31 \
  --delete-file contratos_worldclass_wcg-guayaquil_cash_20260709.csv

