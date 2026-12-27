"""Dessine les cases de la collection « univers » : couverture WebP 480 x 270 et animation GIF jouée quand la case est sélectionnée.
Usage : python3 outils/images-univers.py [case…]      (rsvg-convert, Pillow, numpy et la police libre Anton)
Dessins originaux : aucun personnage connu, aucun logo."""
import importlib.util,math,os,sys
S=importlib.util.spec_from_file_location('ik',os.path.join(os.path.dirname(os.path.abspath(__file__)),'images-kids.py')); K=importlib.util.module_from_spec(S); S.loader.exec_module(K)
c,e,r,p,l,g,etoile,eclat,sin,cos=K.c,K.e,K.r,K.p,K.l,K.g,K.etoile,K.eclat,K.sin,K.cos
K.ICI=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','images','univers'); K.DUREE=90; N=12
def fond(a,b,k='z',x=.72,y=.42): return f'<defs><radialGradient id="{k}" cx="{x}" cy="{y}" r=".85"><stop offset="0" stop-color="{a}"/><stop offset="1" stop-color="{b}"/></radialGradient></defs><rect width="480" height="270" fill="url(#{k})"/>'
def titre(L,bord='#0a0508',taille=62):
    s=''; h=taille*1.08; y=270-20-h*(len(L)-1)
    for i,t in enumerate(L):
        a=f'x="22" y="{y+i*h:.1f}" font-family="Anton" font-size="{taille}" letter-spacing="1" stroke-linejoin="round"'
        s+=f'<text {a} fill="{bord}" stroke="{bord}" stroke-width="15" opacity=".88">{t}</text><text {a} fill="#fff">{t}</text>'
    return s
def flamme(x,y,L,h,t,f,d=0):      # langue de feu vers la gauche
    w=1+.12*sin(t*2,d); v=6*sin(t*2,d+.3); L*=w
    return p(f'M{x} {y} C{x-L*.25:.1f} {y-h:.1f} {x-L*.6:.1f} {y-h*.9+v:.1f} {x-L:.1f} {y+v*1.6:.1f} C{x-L*.65:.1f} {y+h*.35+v:.1f} {x-L*.55:.1f} {y+h*1.05:.1f} {x-L*.2:.1f} {y+h*.75:.1f} Z',f)
def royaumes(t):
    s=fond('#ff8a3c','#3a0b12',y=.5)+c(372,122,86,'#ffd9a0',opacity='.9')+c(372,122,104,'#ffb36b',opacity='.25')
    s+=p('M250 270 V206 h12 v-12 h10 v12 h12 v-40 l16 -24 l16 24 v40 h14 v-12 h10 v12 h12 v-62 l18 -30 l18 30 v62 h14 v-12 h10 v12 h12 v-34 l15 -22 l15 22 v34 h14 v-12 h10 v12 h12 V270Z','#1c070c')
    for x,y in((296,184),(364,160),(364,184),(432,190)): s+=r(x,y,8,13,3,'#ffcf6b',opacity=f'{.75+.25*sin(t*2,x/50):.2f}')
    b=5*sin(t); a=30*sin(t); D='#16060a'; R='#7c1420'
    q=l(f'M392 {92+b:.1f} C430 {96+b:.1f} 446 {70+b+4*sin(t,.2):.1f} 468 {84+b+7*sin(t,.3):.1f}',D,11)+p(f'M462 {74+b+7*sin(t,.3):.1f} l18 12 l-20 8Z',D)
    aile=lambda z,f:g(p('M0 0 C14 -34 44 -66 92 -74 C82 -60 84 -50 90 -38 C74 -42 66 -34 66 -20 C52 -26 42 -18 40 -4 C28 -10 12 -6 0 0Z',f),352,82+b,z)
    q+=aile(-18-a*.9,R)+e(368,92+b,34,17,D)+aile(-4-a,D)
    q+=l(f'M344 {88+b:.1f} C326 {80+b:.1f} 326 {58+b:.1f} 304 {58+b:.1f}',D,17)+p(f'M314 {46+b:.1f} C296 {42+b:.1f} 280 {50+b:.1f} 262 {58+b:.1f} L268 {64+b:.1f} L290 {66+b:.1f} L272 {74+b:.1f} C288 {80+b:.1f} 306 {76+b:.1f} 316 {66+b:.1f}Z',D)+p(f'M304 {48+b:.1f} l16 -18 l-2 20Z M312 {52+b:.1f} l20 -12 l-8 18Z',D)+c(294,55+b,3.4,'#ffd84d')
    q+=l(f'M356 {104+b:.1f} l-8 14 M384 {104+b:.1f} l6 14',D,7)
    F=flamme(268,66+b,150,26,t,'#ff5a1f')+flamme(268,66+b,112,18,t,'#ffa52b',.2)+flamme(268,66+b,70,10,t,'#fff0a8',.4)
    for i in range(5):
        u=(t+i/5)%1; F+=c(180-90*u+10*i,60+30*math.sin(i*2.1)-26*u,3.2*(1-u)+.6,'#ffd07a',opacity=f'{1-u:.2f}')
    return s+g(F+q,26,30,0,.9)+titre(['DRAGONS ET','ROYAUMES'],'#2a0509',56)
def fantastique(t):
    s=fond('#7b3ff2','#150a3a')
    for i in range(16):
        x=(37*i*7)%480; y=(53*i*5)%200; s+=eclat(x,y,2.5+3.5*abs(sin(t,i/7)),'#cfc0ff')
    s+=e(362,236,78,16,'#0b0522',opacity='.55')+p('M306 238 C314 206 410 206 418 238Z','#c9952b')+e(362,238,56,9,'#8a6212')+r(318,204,88,12,6,'#ffcf5a')
    s+=c(362,124,88,'#b79bff',opacity='.35')+c(362,124,80,'#3a1c96')+c(362,124,80,'#5b34d6',opacity='.55')
    for k,(q,f,o) in enumerate(((60,'#8df3ff',.85),(44,'#ff8ff0',.8),(28,'#ffffff',.9))):
        a=360*t*(1 if k%2 else -1)+k*70; s+=g(l(f'M{q} 0 A{q} {q*.52:.1f} 0 0 1 {-q*.6:.1f} {q*.4:.1f}',f,9-2*k,opacity=o)+l(f'M{-q} 0 A{q} {q*.52:.1f} 0 0 1 {q*.6:.1f} {-q*.4:.1f}',f,9-2*k,opacity=o),362,124,a)
    s+=c(362,124,12+2*sin(t*2),'#fff')+eclat(362,124,30+7*sin(t*2),'#fff')
    s+=l('M312 92 C318 72 336 60 352 58','#ffffff',9,opacity='.75')+c(308,108,5,'#fff',opacity='.75')
    for i in range(7):
        a=2*math.pi*(t+i/7); s+=eclat(362+112*math.cos(a),124+36*math.sin(a),5+4*(math.sin(a)+1)/2,'#ffe58a' if i%2 else '#8df3ff')
    return s+titre(['FANTASTIQUE','TOUT NEUF'],'#12062e',54)
def gore(t):
    s=fond('#d8232a','#2b0206')
    for x,y,q in((60,70,15),(108,42,8),(176,96,11),(222,54,7),(438,214,16),(300,226,9)): s+=c(x,y,q,'#7d0a10',opacity='.8')+c(x+q*1.3,y+q*.7,q*.4,'#7d0a10',opacity='.8')
    v=lambda i:1.8*sin(t*6,i/3); X,Y=v(0),v(1)
    lame=p('M0 -17 H150 C168 -17 178 -9 178 0 C178 9 168 17 150 17 H0Z','#cfd6dd')+p('M0 -7 H146 C156 -7 161 -4 161 0 C161 4 156 7 146 7 H0Z','#8f9aa5')
    dents=''.join(p(f'M{x:.1f} {-17*z} l6 {-9*z} l6 {9*z}Z','#3a4149') for z in(1,-1) for i in range(11) for x in(((i*15+15*((t*4)%1)*z)%158)-2,))+''.join(p(f'M176 {y} l10 4 l-10 6Z','#3a4149') for y in(-10,0))
    sang=p('M96 -17 H150 C168 -17 178 -9 178 0 C178 9 168 17 150 17 H120 C128 6 112 2 118 -5 C104 -6 108 -12 96 -17Z','#b20d16')
    corps=r(-104,-36,108,76,16,'#ff8a00')+r(-96,-28,92,26,10,'#ffb23e')+r(-84,8,52,22,8,'#3b2a20')+l('M-92 -34 C-92 -70 -20 -70 -16 -34','#262b31',15)+r(-150,-10,56,20,10,'#262b31')+r(-150,-10,18,46,9,'#262b31')+l('M-148 34 H-98','#262b31',13)+c(-20,22,8,'#3b2a20')
    s+=g(dents+lame+sang+corps,322+X,150+Y,-24)
    for i in range(6):
        u=(t*2+i/6)%1; s+=c(446+34*u*math.cos(i*1.9),92-46*u*math.sin(i*1.3+.6),6*(1-u)+1.5,'#ff3b41',opacity=f'{1-u:.2f}')
    d='M0 0 H480 V20 '; 
    for i in range(12):
        x=480-40*i; h=(20,58,30,78,26,46,88,34,60,24,70,36)[i]+7*sin(t,i/5); d+=f'L{x-4} 18 C{x-8} 22 {x-8} {h-10:.1f} {x-10} {h-6:.1f} C{x-10} {h+6:.1f} {x-26} {h+6:.1f} {x-26} {h-6:.1f} C{x-28} {h-12:.1f} {x-30} 22 {x-36} 18 '
    s+=p(d+'L0 20Z','#8c0a12')+p(d+'L0 20Z','#c4121b',transform='translate(0 -7)')
    for i,x in enumerate((57,209,343)):
        u=(t+i/3)%1; s+=p(f'M{x} {90+150*u*u:.1f} c-7 12 -8 18 0 20 c8 -2 7 -8 0 -20Z','#c4121b',opacity=f'{1-.6*u:.2f}')
    return s+titre(['TRASH','ET GORE'],'#1e0104',66)
def rires(t):
    m=abs(sin(t*2)); b=-5*m; s=fond('#37c48b','#06281f')
    for i,(x,y,z,q) in enumerate(((60,64,-14,34),(150,42,8,26),(212,92,-8,22))):
        o=.35+.65*abs(sin(t,i/3)); s+=g(f'<text font-family="Anton" font-size="{q}" fill="#c8ffe6" opacity="{o:.2f}">HA !</text>',x,y-4*sin(t,i/3),z)
    k=p('M362 40 C300 40 276 84 284 128 C288 148 298 156 300 172 H424 C426 156 436 148 440 128 C448 84 424 40 362 40Z','#f7f1df')
    k+=e(330,112,23,25,'#17352b')+e(394,112,23,25,'#17352b')+c(332+4*sin(t),114,9,'#ffd84d')+c(396+4*sin(t),114,9,'#ffd84d')+l('M308 78 Q326 66 346 80 M380 80 Q400 66 418 78','#cabf9f',6)
    k+=r(310,160,104,20,6,'#f7f1df')+''.join(l(f'M{x} 162 V180','#a89c7a',4) for x in range(326,412,14))
    k+=c(362,140,17,'#ff2f3f')+c(356,133,5,'#ffb3b8')
    k+=g(p('M-34 0 L0 -58 L34 0 C16 8 -16 8 -34 0Z','#ff3d8b')+p('M-22 -20 L-13 -36 L17 -28 L24 -16Z','#ffd84d')+c(0,-60,10,'#fff'),362,46,-14)
    j=g(p('M312 190 H412 C414 216 396 236 362 236 C328 236 310 216 312 190Z','#e9dfc3')+''.join(l(f'M{x} 190 V205','#a89c7a',4) for x in range(326,412,14)),0,20*m-6)
    s+=e(362,256,66,9,'#021510',opacity='.5')+g(r(312,176+b,100,24+18*m,8,'#4a0a18')+g(j,0,b)+g(k,0,b,3*sin(t),1,362,120),62,44,0,.83)
    return s+titre(['RIRE ET','TREMBLER'],'#04211a',62)
def comedies(t):
    s=fond('#ffd23e','#f0641e')
    for i in range(12): s+=p('M362 150 L342 -190 L382 -190Z','#fff3b0',opacity='.28',transform=f'rotate({30*i+30*t:.1f} 362 150)')
    pop=lambda x,y,q,a:g(c(0,0,11,'#fff8e1')+c(11,-5,9,'#fff')+c(-9,-7,10,'#fff')+c(3,-12,9,'#fffdf4')+c(2,3,5,'#ffd98a'),x,y,a,q)
    for i in range(6):
        u=(t+i/6)%1; X=362+(i-2.5)*36*(.35+u); Y=120-118*math.sin(math.pi*u)*(.75+.09*(i%3)); s+=pop(X,Y,1.05,220*u+i*50)
    for x,y,q in((316,112,1.5),(342,98,1.7),(372,94,1.8),(402,102,1.6),(420,116,1.3),(330,120,1.4),(390,118,1.6)): s+=pop(x,y+2*sin(t*2,x/90),q,x)
    s+=p('M296 118 H436 L418 246 H314Z','#fff')+''.join(p(f'M{296+28*i} 118 H{310+28*i} L{314+20.8*i+10.4:.1f} 246 H{314+20.8*i:.1f}Z','#e0202f') for i in range(5))
    m=abs(sin(t*2)); s+=c(366,186,40,'#ffd84d')+l('M342 176 Q350 166 358 176 M374 176 Q382 166 390 176','#5a2b00',6)+p(f'M342 190 H390 C390 {204+16*m:.1f} 380 {214+10*m:.1f} 366 {214+10*m:.1f} C352 {214+10*m:.1f} 342 {204+16*m:.1f} 342 190Z','#7a1020')+e(366,210+8*m,12,5,'#ff7a8a')+r(346,190,40,7,2,'#fff')
    s+=p(f'M334 {182+6*m:.1f} c-9 8 -9 15 -2 16 c7 0 7 -8 2 -16Z M398 {182+6*m:.1f} c9 8 9 15 2 16 c-7 0 -7 -8 -2 -16Z','#4ec3ff')
    return s+titre(['COMÉDIES','DU MOMENT'],'#5a1a00',56)
def pepites(t):
    s=fond('#1f8fd6','#04122e')
    for i in range(10): s+=p('M362 128 L346 -170 L378 -170Z','#9fe6ff',opacity='.16',transform=f'rotate({36*i+36*t:.1f} 362 128)')
    s+=p('M196 270 L240 222 L282 246 L330 214 L384 240 L430 210 L480 236 V270Z','#07203f')+p('M250 270 L300 240 L352 258 L410 236 L480 262 V270Z','#0c315c')
    b=4*sin(t); P=[(-84,-34),(-48,-72),(48,-72),(84,-34),(0,76)]; f=lambda L,q:p('M'+' L'.join(f'{x} {y}' for x,y in L)+'Z',q)
    d=f(P,'#35c8ff')+f([(-84,-34),(-48,-72),(-30,-34)],'#8fe8ff')+f([(-48,-72),(0,-72),(-30,-34)],'#c9f6ff')+f([(0,-72),(48,-72),(30,-34)],'#8fe8ff')+f([(0,-72),(30,-34),(-30,-34)],'#eafcff')+f([(48,-72),(84,-34),(30,-34)],'#4fd3ff')+f([(-84,-34),(-30,-34),(0,76)],'#1fa9ee')+f([(-30,-34),(30,-34),(0,76)],'#6fdcff')+f([(30,-34),(84,-34),(0,76)],'#1286cf')
    w=-120+260*t; d+=f'<clipPath id="dia"><path d="M-84 -34 L-48 -72 L48 -72 L84 -34 L0 76Z"/></clipPath><g clip-path="url(#dia)">'+p(f'M{w:.1f} -90 h26 l-60 180 h-26Z','#fff',opacity='.7')+'</g>'
    s+=g(d,362,124+b,3*sin(t),1.12)
    for x,y,q,f1,f2 in((272,226,.3,'#ff5fa2','#ffb0d0'),(446,222,.34,'#ffd84d','#fff0a8'),(300,250,.22,'#5df0a8','#c4ffe0')): s+=g(f(P,f1)+f([(-48,-72),(48,-72),(30,-34),(-30,-34)],f2),x,y,0,q)
    for i,(x,y) in enumerate(((284,62),(438,58),(430,170),(300,176),(120,60),(204,40),(60,110))): s+=eclat(x,y,15*max(0,sin(t,i/7)),'#fff')
    return s+titre(['PÉPITES'],'#021026',76)
CASES={'royaumes':royaumes,'fantastique':fantastique,'gore':gore,'rires':rires,'comedies':comedies,'pepites':pepites}
if __name__=='__main__':
    os.makedirs(K.ICI,exist_ok=True)
    for k,f in CASES.items():
        if sys.argv[1:] and k not in sys.argv[1:]: continue
        L=[K.rendre(f(i/N)) for i in range(N)]; print(k,K.couverture(L[3],k),K.animation(L,k),flush=True)
