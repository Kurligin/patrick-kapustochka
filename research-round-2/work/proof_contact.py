import subprocess,sys,json,base64,io
from PIL import Image,ImageOps
from pathlib import Path as P
pdf=sys.argv[1];pages=list(map(int,sys.argv[2:]));width=660; col=2; h=round(width*297/210);a=Image.new('RGB',(col*(width+6)+6,((len(pages)+col-1)//col)*(h+6)+6),'#b2b5b7');
for j,i in enumerate(pages):
 raw=subprocess.check_output(['pdftoppm','-scale-to-x',str(width),'-scale-to-y','-1','-singlefile','-f',str(i),'-l',str(i),'-png',pdf]);im=Image.open(io.BytesIO(raw));a.paste(im,(6+(j%col)*(width+6),6+(j//col)*(h+6)))
a.save('work/proof/contact.jpg',quality=90)
