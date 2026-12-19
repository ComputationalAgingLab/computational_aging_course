import csv,random,json,sys
from pathlib import Path
src=Path(sys.argv[1])
a=[r for r in csv.DictReader(open(src/'checked.csv')) if int(r['batch'][-2:])<=10]
topics=json.loads((src/'jobs.json').read_text())
random.Random(17391).shuffle(a)
print('\n'.join(str(i)+' '+topics['refs-%02d'%i].split('relevant to ')[1].split('. Include')[0] for i in range(1,11)))
for i,r in enumerate(a,1):print(i,r['registered'])
