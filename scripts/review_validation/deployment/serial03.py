from pathlib import Path
import time,subprocess as sp
while not Path('f03/prep.json').exists():
 if 'Traceback' in Path('prepare03.log').read_text() and all('COST' in Path(f'f03/prepbuild{j}.log').read_text() for j in range(8)):break
 time.sleep(10)
Path('serial.cfg').write_text(Path('prep.cfg').read_text())
Path('data/serial.csv').write_text(Path('data/eight.csv').read_text())
for mask in [10,3,170,30,15,255]:
 with open(f'f03/serial_{mask}.log','w') as f:
  sp.run(['taskset','-c','45','f03/driver','serial',str(mask)],stdout=f,stderr=f,check=True)
 print(mask)
