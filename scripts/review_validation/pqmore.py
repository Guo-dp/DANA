from pathlib import Path
s=Path('pqv.py').read_text()
src=next(Path('val1').glob('RangePQ-*/src'))
import shutil
dst=Path('val1/safepq')
shutil.copytree(src,dst,dirs_exist_ok=True)
f=dst/'segr.h'
f.write_text(f.read_text().replace('std::partial_sort(scores.begin(), scores.begin() + topk','topk=std::min(topk,(int)scores.size());std::partial_sort(scores.begin(), scores.begin() + topk'))
exec(s[:s.index("Path('data/valbase")] + s[s.index('sp.run([\'g++'):s.index('rng=')].replace("str(src/","str(dst/") + "z=np.load('val1/enc.npz');c=z['c'];codes=z['codes']\n" +s[s.index('g=main.'):].replace('64,256,512','1024,2048').replace('val1/pq.csv','val1/more.csv'))
