import sys
sys.path.insert(0, 'src')

from worldclass_scraper.schemas import REGISTRY, registered_names

print('Registrados:', registered_names())
for name, schema in REGISTRY.items():
    print(f'  {schema}')
    print(f'    required : {schema.required_fields()}')
    print(f'    optional : {schema.optional_fields()}')
    cfg = schema.as_site_config()
    print(f'    base_url : {cfg["base_url"]}')
    print(f'    sedes    : {len(schema.sedes)}')
