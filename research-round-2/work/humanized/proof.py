from pathlib import Path as P
import subprocess,io
from PIL import Image
work=P('work/humanized');canvas=Image.new('RGB',(1408,1976),'#C9D0D3')
for j,n in enumerate([1,3,20,24]):
 raw=subprocess.check_output(['pdftoppm','-png','-scale-to','978','-singlefile','-f',str(n),'-l',str(n),'product-brief-v2-humanized.pdf']); img=Image.open(io.BytesIO(raw)).convert('RGB');canvas.paste(img,(6+(j%2)*704,6+(j//2)*988));
canvas.save(work/'proof.jpg',quality=93)
