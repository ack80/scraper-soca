import sys
sys.path.insert(0, 'src')
from worldclass_scraper.modules.exporters import ExcelExporter, ExportOrchestrator

orch = ExportOrchestrator(ExcelExporter('output/worldclass'), 'output/worldclass')

checks = [
    ('wcg-guayaquil', 'cash',        'worldclass'),
    ('wcg-guayaquil', 'gasto-legal', 'worldclass'),
    ('wc-santo-domingo', 'cero',     'worldclass'),
    ('wc-santo-domingo', 'proce',    'worldclass'),
]

for sede, estado, mode in checks:
    idx = orch.read_index(sede, estado, mode)
    print(f'{sede:<22} {estado:<14} extraidos={idx.get("extraidos",0):>4}  ultima_pag={idx.get("ultima_pagina","-")}  migrated={idx.get("migrated",False)}')
