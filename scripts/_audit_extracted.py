import csv
import glob

total = 0
contracts = set()

for f in sorted(glob.glob('output/**/*.csv', recursive=True)):
    with open(f, encoding='utf-8-sig') as fh:
        rows = list(csv.DictReader(fh))
    if rows and 'Numero_Contrato' in rows[0]:
        nums = {r['Numero_Contrato'] for r in rows if r.get('Numero_Contrato')}
        contracts.update(nums)
        print(f"{len(rows):>4} rows  {f}")
        total += len(rows)

print("---")
print(f"Total rows  : {total}")
print(f"Unique nums : {len(contracts)}")
if contracts:
    print(f"Sample      : {sorted(contracts)[:5]}")
