"""Dessine les images des cases « À découvrir » ajoutées depuis l'espace de travail (WebP 800 x 450), dans le style des premières.
Usage : python3 outils/images-decouvrir.py      (il faut Google Chrome, Pillow et la police libre Open Sans)"""
import os,subprocess,tempfile
from PIL import Image
ICI=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','images')
REPLAY='<g fill="none" stroke="#fff" stroke-width="10" stroke-linecap="round" stroke-linejoin="round"><path d="M627 172 A52 52 0 1 1 622 206"/><path d="M622 138 V173 H657"/></g><path d="M664 181 L692 199 L664 217Z" fill="#fff" stroke="#fff" stroke-width="6" stroke-linejoin="round"/>'
CLAP='<g fill="none" stroke="#fff" stroke-width="10" stroke-linejoin="round" stroke-linecap="round"><rect x="622" y="186" width="100" height="62" rx="7"/><path d="M620 178 L716 150 L711 132 L615 160Z"/></g><g stroke="#fff" stroke-width="9"><path d="M640 153 L655 168 M668 145 L683 160"/></g><path d="M660 203 L688 217 L660 231Z" fill="#fff" stroke="#fff" stroke-width="5" stroke-linejoin="round"/>'
CASES={'replay':('Replay des chaînes','TF1+, M6+, france.tv et Arte',('#157f40','#14533f','#13384a'),REPLAY),'cine-maison':('Ciné à la maison','Passés en salle, déjà visibles chez toi',('#7c2bd4','#5a1fa3','#2b1562'),CLAP)}
def dessin(t,st,c,icone):
    carte=lambda x,y,o:f'<rect x="{x-75}" y="{y-109}" width="150" height="218" rx="15" fill="#fff" opacity="{o}" transform="rotate(8.5 {x} {y})"/>'
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="800" height="450"><defs><linearGradient id="a" x1="0" y1=".1" x2="1" y2=".75"><stop offset="0" stop-color="{c[0]}"/><stop offset=".55" stop-color="{c[1]}"/><stop offset="1" stop-color="{c[2]}"/></linearGradient><linearGradient id="b" x1="0" y1="0" x2="0" y2="1"><stop offset=".53" stop-color="#000" stop-opacity="0"/><stop offset="1" stop-color="#000" stop-opacity=".55"/></linearGradient></defs>
<rect width="800" height="450" fill="url(#a)"/>{carte(524,233,.11)}{carte(612,221,.16)}{carte(704,208,.24)}<rect width="800" height="450" fill="url(#b)"/>{icone}
<text x="47" y="357" font-family="Open Sans" font-weight="800" font-size="69" letter-spacing="-1" fill="#fff">{t}</text><text x="48" y="409" font-family="Open Sans" font-weight="600" font-size="33" fill="#fff" opacity=".86">{st}</text></svg>'''
for k,v in CASES.items():
    with tempfile.TemporaryDirectory() as d:
        open(d+'/a.html','w',encoding='utf-8').write('<!doctype html><meta charset=utf-8><style>body{margin:0}svg{display:block}</style>'+dessin(*v))
        subprocess.run(['google-chrome','--headless=new','--no-sandbox','--hide-scrollbars','--force-device-scale-factor=1','--window-size=800,450',f'--screenshot={d}/a.png',f'file://{d}/a.html'],check=True,capture_output=True); Image.open(d+'/a.png').convert('RGB').crop((0,0,800,450)).save(f'{ICI}/{k}.webp',quality=90)
    print(k)
