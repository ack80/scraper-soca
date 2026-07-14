import argparse
import asyncio
import os
from worldclass_scraper.schemas import registered_names
from worldclass_scraper.scraper import main as scraper_main

DEFAULT_OUTPUT_DIR = 'output'
DEFAULT_LOG_DIR = 'logs'


def build_parser():
    sites = registered_names()
    parser = argparse.ArgumentParser(description='Scraper de contratos')
    parser.add_argument(
        '--mode', default='todos',
        choices=['todos'] + sites,
        help=f'Sitio a procesar: todos | {" | ".join(sites)} (default: todos)',
    )
    parser.add_argument('--timing-factor', type=float, default=1.0, help='Factor de espera para el scraper')
    parser.add_argument('--headless', action='store_true', help='Ejecutar en modo headless')
    parser.add_argument('--no-headless', dest='headless', action='store_false', help='Mostrar navegador')
    parser.set_defaults(headless=True)
    parser.add_argument('--log-dir', default=DEFAULT_LOG_DIR, help='Directorio de archivos de log')
    parser.add_argument('--output-dir', default=DEFAULT_OUTPUT_DIR, help='Directorio de salida')
    parser.add_argument('--contract-url', default='', help='URL de contrato directo para extraer un solo contrato')
    parser.add_argument('--estado', default='', help='Estado a extraer; vacío = todos los estados')
    parser.add_argument('--sede', default='', help='Sede a procesar; vacío = sede por defecto del schema')
    parser.add_argument('--csv', action='store_true', default=None, help='Exportar resultado a CSV')
    parser.add_argument('--xlsx', action='store_true', default=None, help='Exportar resultado a Excel')
    parser.add_argument('--check-server', action='store_true', default=False, help='Verificar si el servidor está online antes de empezar')
    parser.add_argument('--limit', type=int, default=0, metavar='N', help='Máximo de contratos por estado. 0 = todos')
    parser.add_argument('--resume', action='store_true', default=False, help='Reanudar desde índices de progreso existentes')
    parser.add_argument('--fecha-inicio', default='', metavar='YYYY-MM-DD', help='Fecha inicial del filtro. Sin valor usa la del schema (.env)')
    parser.add_argument('--fecha-fin',    default='', metavar='YYYY-MM-DD', help='Fecha final del filtro. Sin valor usa la del schema (.env)')
    parser.add_argument('--update-file',  default='', metavar='ARCHIVO.csv', help='Refresca filas existentes en el CSV indicado. Conserva valores anteriores si la extracción devuelve vacío.')
    parser.add_argument('--add-file',     default='', metavar='ARCHIVO.csv', help='Añade contratos nuevos al CSV indicado. Ignora duplicados por Numero_Contrato.')
    parser.add_argument('--delete-file',  default='', metavar='ARCHIVO.csv', help='Elimina del CSV indicado las filas dentro del rango --fecha-inicio/--fecha-fin. Requiere ambas fechas.')
    return parser


def main():
    parser = build_parser()
    args = parser.parse_args()

    log_dir = args.log_dir
    output_dir = args.output_dir
    if log_dir == DEFAULT_LOG_DIR:
        log_dir = os.path.join(log_dir, args.mode)
    if output_dir == DEFAULT_OUTPUT_DIR:
        output_dir = os.path.join(output_dir, args.mode)

    asyncio.run(
        scraper_main(
            mode=args.mode,
            headless=args.headless,
            timing_factor=args.timing_factor,
            log_dir=log_dir,
            output_dir=output_dir,
            contract_url=args.contract_url,
            estado=args.estado,
            sede=args.sede,
            export_csv=args.csv,
            export_xlsx=args.xlsx,
            check_server=args.check_server,
            limit=args.limit,
            resume=args.resume,
            fecha_inicio=args.fecha_inicio,
            fecha_fin=args.fecha_fin,
            update_file=args.update_file,
            add_file=args.add_file,
            delete_file=args.delete_file,
        )
    )


if __name__ == '__main__':
    main()
