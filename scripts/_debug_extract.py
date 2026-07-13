import sys, asyncio
sys.path.insert(0, 'src')
from worldclass_scraper.modules.extractors import ContractExtractor
from worldclass_scraper.schemas.worldclass import WorldclassSchema

class FakeInputHandle:
    def __init__(self, value):
        self._value = value
    async def input_value(self):
        return self._value

class FakeLocator:
    def __init__(self, text):
        self._text = text
    async def text_content(self):
        return self._text

class FakePage:
    def __init__(self):
        self._inputs = {
            'input[placeholder="Nombre"]':   ['Juan', 'Maria'],
            'input[placeholder="Apellido"]': ['Perez', 'Lopez'],
            'input[placeholder="Cedula"]':   ['1234567890', '0987654321'],
            'input[placeholder="Celular"]':  ['0991234567', ''],
            'input[placeholder="eMail"]':    ['juan@test.com', ''],
        }
    def locator(self, sel):
        return FakeLocator('Fecha de Creacion: 1 DE ENERO DE 2025\nValor: $1000\nTotal: $200')
    async def query_selector_all(self, sel):
        return [FakeInputHandle(v) for v in self._inputs.get(sel, [])]
    async def evaluate(self, expr):
        if 'card-header' in expr or 'document.title' in expr:
            return 'WCG123'
        if 'Cuota Inicial' in expr:
            return '150'
        if 'Saldo' in expr:
            return {'inicial': {'cuotas': '3', 'fecha': '2025-05-01'}, 'restante': {'cuotas': '12', 'fecha': '2025-06-01'}}
        if 'Comentario' in expr or 'COMENTARIO' in expr:
            return 'comentario test'
        return ''

async def main():
    schema = WorldclassSchema()
    extractor = ContractExtractor(schema=schema, output_dir='/tmp')
    page = FakePage()
    datos = await extractor.extract(page, 'http://example.com/87', 'PROCE', 'WCG - GUAYAQUIL')
    if datos is None:
        print('NONE — campos required vacios:')
        # extraer manualmente para ver qué está vacío
        from worldclass_scraper.modules.schema import ExtractType
        body = 'Fecha de Creacion: 1 DE ENERO DE 2025'
        for f in schema.fields:
            if f.required:
                if f.extract_type == ExtractType.INPUT:
                    handles = await page.query_selector_all(f'input[placeholder="{f.placeholder}"]')
                    val = await handles[f.index].input_value() if len(handles) > f.index else ''
                elif f.extract_type == ExtractType.FECHA_CREACION:
                    val = ContractExtractor._extract_fecha_creacion(body)
                else:
                    val = 'COMPUTED'
                print(f'  {f.name}: {repr(val)}')
    else:
        print('OK')
        for k, v in datos.items():
            if v:
                print(f'  {k}: {v}')

asyncio.run(main())
