"""Dessine les couvertures des collections Kids (WebP 480 x 270) et les petites animations de « Mes mondes préférés » (GIF en boucle).
Usage : python3 outils/images-kids.py [identifiant…]      (il faut rsvg-convert, Pillow, numpy et la police libre Comic Relief)
Dessins originaux : aucun personnage connu, aucun logo. Les noms des studios et des services sont écrits en toutes lettres."""
import io,math,os,subprocess,sys
import numpy as np
from PIL import Image
ICI=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','images','kids'); N=10; DUREE=110      # images par animation, millisecondes par image
sin=lambda t,d=0:math.sin(2*math.pi*(t+d)); cos=lambda t,d=0:math.cos(2*math.pi*(t+d))
# --- petites formes ---
def c(x,y,r,f,**k): return f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r:.1f}" fill="{f}"{att(k)}/>'
def e(x,y,a,b,f,**k): return f'<ellipse cx="{x:.1f}" cy="{y:.1f}" rx="{a:.1f}" ry="{b:.1f}" fill="{f}"{att(k)}/>'
def r(x,y,l,h,a,f,**k): return f'<rect x="{x:.1f}" y="{y:.1f}" width="{l:.1f}" height="{h:.1f}" rx="{a}" fill="{f}"{att(k)}/>'
def p(d,f,**k): return f'<path d="{d}" fill="{f}"{att(k)}/>'
def l(d,s,w,**k): return f'<path d="{d}" fill="none" stroke="{s}" stroke-width="{w}" stroke-linecap="round" stroke-linejoin="round"{att(k)}/>'
def att(k): return ''.join(f' {a.replace("_","-")}="{v}"' for a,v in k.items())
def g(s,x=0,y=0,a=0,z=1,ox=0,oy=0): return f'<g transform="translate({x:.2f} {y:.2f}) rotate({a:.2f} {ox} {oy}) scale({z})">{s}</g>'
def etoile(x,y,r1,f,n=5,k=.45,a=-90,**o):
    P=[(x+(r1 if i%2==0 else r1*k)*math.cos(math.radians(a+i*180/n)),y+(r1 if i%2==0 else r1*k)*math.sin(math.radians(a+i*180/n))) for i in range(2*n)]
    return f'<polygon points="{" ".join(f"{u:.1f},{v:.1f}" for u,v in P)}" fill="{f}" stroke="{f}" stroke-width="{r1*.18:.1f}" stroke-linejoin="round"{att(o)}/>'
def eclat(x,y,q,f='#fff'): return etoile(x,y,max(.6,q),f,4,.32,0) if q>.7 else ''
def oeil(x,y,q,ferme=False,dx=0,dy=0):
    if ferme: return l(f'M{x-q*.8:.1f} {y} Q{x} {y+q*.8:.1f} {x+q*.8:.1f} {y}','#2b2140',q*.32)
    return c(x,y,q,'#fff')+c(x+dx,y+dy,q*.58,'#2b2140')+c(x+dx-q*.2,y+dy-q*.24,q*.2,'#fff')
def titre(L,y=None,taille=41,x=20,fond='#1d1336',ancre='start',op=.92):
    """Titre en gros : lettres rondes blanches, bord sombre."""
    h=taille*1.02; y=y if y is not None else 270-20-h*(len(L)-1); s=''
    for i,t in enumerate(L):
        t=t.replace('&','&amp;'); a=f'x="{x}" y="{y+i*h:.1f}" font-family="Comic Relief" font-weight="700" font-size="{taille}" text-anchor="{ancre}" letter-spacing=".6" stroke-linejoin="round"'
        s+=f'<text {a} fill="{fond}" stroke="{fond}" stroke-width="{taille*.27:.1f}" opacity="{op}">{t}</text>'+f'<text {a} fill="#fff" stroke="#fff" stroke-width="{taille*.055:.2f}">{t}</text>'
    return s
def page(s): return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 480 270" width="480" height="270"><defs><clipPath id="k"><rect width="480" height="270"/></clipPath></defs><g clip-path="url(#k)">{s}</g></svg>'
FOND=lambda a:f'<rect width="480" height="270" fill="{a}"/>'
# --- Mes mondes préférés : chaque fonction rend le dessin à l'instant t (0 à 1, en boucle) ---
def dragons(t):
    b=2.5*sin(t); F=FOND('#12a594')+c(365,128,118,'#3cc4ab')+e(365,262,170,46,'#0b7d74'); s=''
    for i,(x,y) in enumerate(((60,48),(130,84),(214,36))): F+=e(x,y,30,11,'#3cc4ab')+e(x+14,y-7,18,11,'#3cc4ab')
    aile=14*sin(t); W='M0 0 C-14 -52 -66 -64 -84 -40 C-68 -38 -66 -24 -72 -12 C-54 -18 -42 -6 -42 8 C-28 -4 -10 0 0 0Z'
    s+=g(p(W,'#f2643d'),334,140+b,aile)+g(f'<g transform="scale(-1 1)">{p(W,"#f2643d")}</g>',398,140+b,-aile)
    s+=l(f'M392 214 C440 226 456 {196+4*sin(t):.1f} 446 {170+5*sin(t):.1f}','#ffb03a',22)+p(f'M446 {146+5*sin(t):.1f} l17 26 l-34 0Z','#f2643d',stroke='#f2643d',stroke_width=5,stroke_linejoin='round')
    s+=e(366,186+b,48,50,'#ffb03a')+e(366,196+b,31,36,'#ffe3a1')+''.join(l(f'M{344+3*i} {184+14*i+b:.1f} Q366 {191+14*i+b:.1f} {388-3*i} {184+14*i+b:.1f}','#f5c869',4) for i in range(3))
    s+=e(338,232,20,11,'#ffb03a')+e(394,232,20,11,'#ffb03a')
    s+=''.join(p(f'M{x} {y+b:.1f} l{d} -26 l16 20Z','#f2643d',stroke='#f2643d',stroke_width=4,stroke_linejoin='round') for x,y,d in((336,72,-2),(380,68,16)))
    s+=e(366,102+b,50,42,'#ffb03a')+e(366,122+b,36,22,'#ffcf73')+oeil(347,94+b,12,.45<t<.6,2,1)+oeil(385,94+b,12,.45<t<.6,-2,1)+c(357,117+b,2.8,'#b3541e')+c(375,117+b,2.8,'#b3541e')+l(f'M350 {128+b:.1f} Q366 {139+b:.1f} 382 {128+b:.1f}','#b3541e',4)+c(330,113+b,6,'#ff8f6b')+c(402,113+b,6,'#ff8f6b')
    for i in range(2):
        u=(t+.25+i*.5)%1; s+=c(296-34*u,70-40*u,4+9*u,'#fff',opacity=f'{.9*(1-u):.2f}')
    return F+g(s,-3,8,0,.96)+titre(['Dragons et','dinosaures'],fond='#06423f')
def jouets(t):
    b=2*sin(t); s=FOND('#ffb61e')+c(362,126,116,'#ffcf5e')+r(-10,226,500,60,0,'#f08a00')
    for x,y,q in((56,52,12),(204,40,9),(136,92,8)): s+=etoile(x,y,q,'#ffe49a')
    s+=r(424,176,44,50,7,'#26a65b')+r(431,136,34,40,7,'#e8453c')+etoile(446,202,13,'#fff')+c(448,156,10,'#ffd84d')
    a=16*sin(t)
    s+=g(r(-9,-4,18,58,9,'#3f6fd8')+c(0,58,13,'#ffd84d'),306,128+b,24+a)+g(r(-9,-4,18,58,9,'#3f6fd8')+c(0,58,13,'#ffd84d'),408,128+b,-150-a)
    s+=r(329,200,21,30,6,'#3f6fd8')+r(365,200,21,30,6,'#3f6fd8')+r(321,222,34,14,7,'#e8453c')+r(361,222,34,14,7,'#e8453c')
    s+=r(312,120+b,90,86,16,'#4f8df5')+r(326,136+b,62,42,9,'#dff0ff')
    for i,f in enumerate(('#e8453c','#ffd84d','#26a65b')): s+=c(340+17*i,157+b+(3 if int(t*3)%3==i else 0)*-1,7,f if int(t*N)%3==i else f,opacity=1 if int(t*N/1.7)%3==i else .55)
    s+=r(334,186+b,46,9,4,'#2f62c9')
    s+=l(f'M357 {38+b:.1f} V{56+b:.1f}','#2f62c9',7)+c(357,33+b,10,'#e8453c' if t<.5 else '#ff9a8f')
    s+=r(306,54+b,102,64,20,'#4f8df5')+r(296,74+b,14,26,6,'#e8453c')+r(404,74+b,14,26,6,'#e8453c')+r(318,64+b,78,44,14,'#123a86')+c(341,83+b,11,'#8ef0ff')+c(373,83+b,11,'#8ef0ff')+c(341+3*sin(t),83+b,5,'#123a86')+c(373+3*sin(t),83+b,5,'#123a86')+l(f'M344 {100+b:.1f} Q357 {106+b:.1f} 370 {100+b:.1f}','#8ef0ff',4)
    return s+titre(['Jouets','et robots'],fond='#7a3600')
def animaux(t):
    s=FOND('#7ac943')+c(360,130,118,'#a5e06d')+e(120,276,250,40,'#4e9e24')+e(400,272,190,40,'#4e9e24')
    for x,y in((44,58),(120,36),(214,70)): s+=e(x,y,26,10,'#a5e06d')+e(x+12,y-6,16,10,'#a5e06d')
    b=1.5*sin(t); G,F='#8fa8c9','#7690b5'
    s+=l(f'M442 156 Q462 {170+6*sin(t):.1f} 456 {192+4*sin(t):.1f}',F,7)
    s+=r(338,186,24,48,10,F)+r(416,186,24,48,10,F)+e(392,160+b,64,50,G)+r(352,190,26,46,10,G)+r(402,190,26,46,10,G)
    s+=''.join(e(x,233,5,4,'#e9eef7') for x in(358,366,374,408,416,424))
    q=8*sin(t); s+=g(e(0,0,30,36,F)+e(-2,2,19,24,'#f3b7c6'),366,112+b,q)
    s+=e(320,120+b,44,42,G)
    s+=l(f'M290 {136+b:.1f} C262 {150+b:.1f} 254 {116+3*sin(t):.1f} 262 {88+3*sin(t):.1f} C264 {78+3*sin(t):.1f} 258 {70+3*sin(t):.1f} 250 {68+3*sin(t):.1f}',G,20)
    s+=oeil(312,108+b,9,.6<t<.75,-2,0)+c(334,134+b,8,'#f3b7c6')+l(f'M300 {146+b:.1f} Q314 {158+b:.1f} 328 {149+b:.1f}','#4a5f80',4)
    for i in range(6):
        u=(t+i/6)%1; x=246-66*u; y=62-34*math.sin(math.pi*min(1,u*1.15))+66*u*u; s+=e(x,y,5.5,7,'#2fb6f0',opacity=f'{1-.5*u:.2f}')
    o=2*abs(sin(t)); s+=e(326,72+b-o,15,12,'#ff7a3d')+c(315,60+b-o,9,'#ff7a3d')+p(f'M306 {60+b-o:.1f} l-10 3 l10 4Z','#ffd84d')+c(313,58+b-o,2.4,'#2b2140')+p(f'M338 {70+b-o:.1f} l16 -7 l-4 13Z','#e2572b')
    return s+titre(['Drôles',"d'animaux"],fond='#1f4d0c')
def minions(t):
    b=4*abs(sin(t/1)); s=FOND('#8e44d6')+c(356,130,120,'#a767e6')+e(356,268,190,38,'#6a2bb0')
    for x,y,q in((50,46,7),(110,86,5),(178,40,6),(236,78,5)): s+=c(x,y,q,'#b987ee')
    # petit monstre vert, qui passe la tête
    y=-5*abs(sin(t,.25)); s+=l(f'M440 {150+y:.1f} Q444 {132+y:.1f} 454 {128+y:.1f}','#58b92e',6)+c(455,127+y,7,'#ffd84d')+p(f'M412 238 V{182+y:.1f} a28 30 0 0 1 56 0 V238Z','#7ed957')+oeil(440,180+y,15,.3<t<.42,-2,1)+l(f'M428 {206+y:.1f} Q440 {216+y:.1f} 452 {206+y:.1f}','#2f7a12',4)
    # grand monstre poilu
    poil=''.join(f' L{344+(72+(10 if i%2 else 0))*math.cos(math.radians(a)):.1f} {150-b+(74+(10 if i%2 else 0))*math.sin(math.radians(a)):.1f}' for i,a in enumerate(range(-200,21,10)))
    s+=p(f'M272 236 {poil} L416 236Z','#ff6f91',stroke='#ff6f91',stroke_width=8,stroke_linejoin='round')
    s+=p(f'M300 {92-b:.1f} C288 {74-b:.1f} 288 {56-b:.1f} 296 {46-b:.1f} C304 {60-b:.1f} 314 {68-b:.1f} 324 {80-b:.1f}Z','#ffe9b8')+p(f'M388 {92-b:.1f} C400 {74-b:.1f} 400 {56-b:.1f} 392 {46-b:.1f} C384 {60-b:.1f} 374 {68-b:.1f} 364 {80-b:.1f}Z','#ffe9b8')
    f=.62<t<.78; s+=oeil(316,130-b,14,f,1,1)+oeil(344,118-b,17,f,0,1)+oeil(373,130-b,14,f,-1,1)
    s+=p(f'M306 {164-b:.1f} Q344 {180-b:.1f} 382 {164-b:.1f} Q374 {204-b:.1f} 344 {204-b:.1f} Q314 {204-b:.1f} 306 {164-b:.1f}Z','#7a1f45')+p(f'M320 {169-b:.1f} l6 13 l7 -10Z M368 {169-b:.1f} l-6 13 l-7 -10Z','#fff')+e(344,196-b,17,8,'#ff9db3')
    return s+titre(['Minions et','petits monstres'],fond='#32105c')
def princesses(t):
    s=FOND('#ff86b8')+c(360,120,122,'#ffa9cd')+e(360,274,220,52,'#e0528f')
    for x,y in((64,56),(196,34)): s+=e(x,y,34,12,'#ffb9d6')+e(x+14,y-8,20,13,'#ffb9d6')+e(x-10,y-5,15,9,'#ffb9d6')
    M,O,T='#fff3fa','#f7d3e6','#7b5be0'
    def tour(x,y,w,h,toit,d):
        z=6*sin(t,d); return r(x-w/2,y,w,h,3,M)+r(x+w*.12,y,w*.38,h,3,O)+p(f'M{x-w/2-7} {y+3} L{x} {y-toit} L{x+w/2+7} {y+3}Z',T,stroke=T,stroke_width=5,stroke_linejoin='round')+l(f'M{x} {y-toit} V{y-toit-20}','#fff',3)+p(f'M{x} {y-toit-21} Q{x+12} {y-toit-26+z:.1f} {x+25} {y-toit-15+z:.1f} Q{x+12} {y-toit-12+z:.1f} {x} {y-toit-8}Z','#ffd84d')+r(x-5,y+18,10,17,5,'#9a7bee')
    s+=tour(296,146,34,90,40,.1)+tour(424,146,34,90,40,.3)+tour(360,92,42,140,48,0)
    s+=r(296,176,128,62,4,M)+''.join(r(298+22*i,166,13,15,3,M) for i in range(6))+p('M340 240 V212 a20 20 0 0 1 40 0 V240Z','#9a5fd0')+p('M346 240 V213 a14 14 0 0 1 28 0 V240Z','#6b3aa8')+r(310,196,11,18,5,'#9a7bee')+r(399,196,11,18,5,'#9a7bee')
    for i,(x,y,q) in enumerate(((264,96,11),(322,52,8),(410,44,10),(456,102,9),(246,40,7),(462,176,8))): s+=eclat(x,y,q*(.55+.45*sin(t,i*.37)),'#fff6b8')
    return s+titre(['Princesses','et magie'],fond='#7a1650')
def heros(t):
    b=4*sin(t); s=FOND('#2f6bff')+c(362,116,116,'#5b8cff')
    for i in range(12): a=math.radians(i*30+15); s+=p(f'M362 116 L{362+700*math.cos(a-.09):.0f} {116+700*math.sin(a-.09):.0f} L{362+700*math.cos(a+.09):.0f} {116+700*math.sin(a+.09):.0f}Z','#4a80ff')
    s+=c(362,116,92,'#6f9bff')
    for x,h,w in((-6,52,50),(48,84,36),(90,44,54),(262,38,40),(306,58,30),(340,34,48),(392,64,34),(430,42,60)): s+=r(x,270-h,w,h+6,3,'#17378f')
    for x,y in((58,200),(70,216),(58,232),(106,240),(316,228),(402,222),(414,236),(450,242)): s+=r(x,y,6,7,1,'#ffd84d')
    z=7*sin(t,.1); s+=p(f'M336 {112+b:.1f} C296 {130+b-z:.1f} 268 {150+b+z:.1f} 240 {150+b+1.6*z:.1f} C262 {172+b+z:.1f} 262 {190+b-z:.1f} 248 {204+b+z:.1f} C300 {206+b-z:.1f} 346 {190+b:.1f} 372 {164+b:.1f}Z','#ff5a36')
    s+=l(f'M352 {176+b:.1f} L322 {204+b:.1f}','#ffb61e',22)+l(f'M370 {178+b:.1f} L352 {212+b:.1f}','#ffb61e',22)+e(316,210+b,13,10,'#ff5a36')+e(347,219+b,13,10,'#ff5a36')
    s+=l(f'M388 {126+b:.1f} L424 {84+b:.1f}','#ffb61e',20)+c(430,77+b,14,'#ffd9b0')+l(f'M344 {134+b:.1f} Q322 {146+b:.1f} 334 {162+b:.1f}','#ffb61e',18)
    s+=p(f'M336 {118+b:.1f} Q366 {102+b:.1f} 398 {118+b:.1f} L388 {180+b:.1f} Q364 {192+b:.1f} 344 {178+b:.1f}Z','#ffb61e')+etoile(367,146+b,17,'#fff')
    s+=c(366,82+b,37,'#ffd9b0')+p(f'M328 {82+b:.1f} C322 {40+b:.1f} 352 {30+b:.1f} 372 {38+b:.1f} C400 {36+b:.1f} 412 {62+b:.1f} 404 {84+b:.1f} C396 {66+b:.1f} 380 {60+b:.1f} 366 {62+b:.1f} C348 {62+b:.1f} 336 {68+b:.1f} 328 {82+b:.1f}Z','#6b3a1e')
    s+=p(f'M331 {80+b:.1f} Q350 {70+b:.1f} 366 {78+b:.1f} Q382 {70+b:.1f} 402 {80+b:.1f} Q400 {98+b:.1f} 382 {96+b:.1f} Q370 {96+b:.1f} 366 {90+b:.1f} Q362 {96+b:.1f} 350 {96+b:.1f} Q333 {98+b:.1f} 331 {80+b:.1f}Z','#e8362a')+oeil(350,85+b,7.5,.5<t<.62,1,0)+oeil(383,85+b,7.5,.5<t<.62,1,0)+l(f'M354 {104+b:.1f} Q367 {114+b:.1f} 380 {104+b:.1f}','#a3472d',4)
    return s+titre(['Super-héros'],taille=48,fond='#0e2266')
def compagnons(t):
    s=FOND('#ff8a3d')+c(362,128,118,'#ffa768')+e(362,272,200,42,'#d9611a')
    for x,y,q in((52,52,1),(150,34,.8),(216,86,.7)): s+=g(e(0,6,11,9,'#ffb27c')+c(-12,-5,4.6,'#ffb27c')+c(-4.5,-11,4.6,'#ffb27c')+c(4.5,-11,4.6,'#ffb27c')+c(12,-5,4.6,'#ffb27c'),x,y,-15,q)
    q=9*sin(t); b=2*sin(t)
    # chien
    s+=p('M262 240 C258 188 280 168 310 168 C340 168 360 188 356 240Z','#c98350')+e(309,220,24,24,'#f6dfc4')
    s+=e(309,124+b,48,44,'#c98350')+g(e(0,24,16,34,'#8a4b27'),266,98+b,14+q*.7)+g(e(0,24,16,34,'#8a4b27'),352,98+b,-14-q*.7)+e(309,142+b,29,23,'#f6dfc4')+oeil(293,115+b,9.5,.4<t<.52,1,1)+oeil(325,115+b,9.5,.4<t<.52,-1,1)+e(309,133+b,9,6.5,'#3a2114')+l(f'M309 {139+b:.1f} V{147+b:.1f} M297 {147+b:.1f} Q303 {154+b:.1f} 309 {147+b:.1f} Q315 {154+b:.1f} 321 {147+b:.1f}','#3a2114',3.5)+p(f'M303 {152+b:.1f} h12 v{8+3*abs(sin(t)):.1f} a6 6 0 0 1 -12 0Z','#ff7d92')
    s+=e(288,240,15,9,'#c98350')+e(330,240,15,9,'#c98350')+r(281,166,57,10,5,'#e8362a')+c(310,179,7,'#ffd84d')
    # chat
    d=-1.5*sin(t); s+=l(f'M440 222 C470 218 474 {186-q:.1f} 460 {166-q:.1f}','#6c7a93',12)+p('M376 240 C374 200 388 184 410 184 C434 184 448 200 446 240Z','#8d9bb5')+e(411,224,18,18,'#eef2fa')
    s+=p(f'M374 {150+d:.1f} L372 {110+d:.1f} L398 {128+d:.1f}Z M448 {150+d:.1f} L450 {110+d:.1f} L424 {128+d:.1f}Z','#8d9bb5',stroke='#8d9bb5',stroke_width=6,stroke_linejoin='round')+p(f'M378 {134+d:.1f} L377 {118+d:.1f} L388 {127+d:.1f}Z M444 {134+d:.1f} L445 {118+d:.1f} L434 {127+d:.1f}Z','#f6a9bd')
    s+=e(411,156+d,40,34,'#8d9bb5')+l(f'M411 {124+d:.1f} v10 M400 {126+d:.1f} v7 M422 {126+d:.1f} v7','#6c7a93',4)+e(411,170+d,21,14,'#eef2fa')+oeil(396,152+d,8.5,.7<t<.82,1,1)+oeil(426,152+d,8.5,.7<t<.82,-1,1)+p(f'M406 {163+d:.1f} h10 l-5 6Z','#f27a97')+l(f'M402 {172+d:.1f} Q406 {177+d:.1f} 411 {172+d:.1f} Q416 {177+d:.1f} 420 {172+d:.1f}','#48536a',3)+l(f'M378 {166+d:.1f} l-16 -3 M378 {173+d:.1f} l-15 3 M444 {166+d:.1f} l16 -3 M444 {173+d:.1f} l15 3','#eef2fa',2.4)
    s+=e(398,240,11,7,'#8d9bb5')+e(424,240,11,7,'#8d9bb5')
    return s+titre(['Chiens, chats','et compagnie'],taille=38,fond='#6e2a05')
def ocean(t):
    s=FOND('#1597e5')+c(362,120,118,'#3db2f2')+p('M0 246 Q60 226 130 244 T270 242 T400 244 T490 236 V280 H0Z','#f4cf7a')
    for x,h,d in((30,60,0),(52,40,.3),(456,74,.15),(438,44,.5)): w=7*sin(t,d); s+=l(f'M{x} 252 C{x-12+w:.1f} {252-h*.4:.1f} {x+14-w:.1f} {252-h*.7:.1f} {x+w:.1f} {252-h}','#19b27a',9)
    b=3*sin(t)
    for i in range(6):
        x=306+22*i; w=9*sin(t,i*.17); s+=l(f'M{x+3} {150+b:.1f} C{x-14+w:.1f} {184+b:.1f} {x+16-w:.1f} {196+b:.1f} {x-6+(i-2.5)*9+w:.1f} {224+b*.4:.1f}','#ff7eb0' if i%2 else '#f4609a',17)
    s+=p(f'M298 {158+b:.1f} C290 {60+b:.1f} 434 {60+b:.1f} 426 {158+b:.1f} Q362 {184+b:.1f} 298 {158+b:.1f}Z','#ff7eb0')+e(334,92+b,13,8,'#ffb0d0',transform=f'rotate(-28 334 {92+b:.1f})')+c(388,82+b,5,'#ffb0d0')
    s+=oeil(342,128+b,14,.5<t<.62,2,1)+oeil(384,128+b,14,.5<t<.62,-2,1)+c(322,148+b,7,'#ff4f86',opacity=.7)+c(404,148+b,7,'#ff4f86',opacity=.7)+p(f'M351 {146+b:.1f} Q363 {150+b:.1f} 375 {146+b:.1f} Q373 {161+b:.1f} 363 {161+b:.1f} Q353 {161+b:.1f} 351 {146+b:.1f}Z','#8d1f52')
    x=78+6*sin(t); q=8*sin(t*2); s+=g(e(0,0,25,16,'#ffd84d')+g(p('M0 0 L-20 -14 Q-14 0 -20 14Z','#ffad1f'),-21,0,q)+p('M-4 -15 Q8 -27 14 -13Z','#ffad1f')+l('M-3 -14 V14 M-13 -11 V11','#ffad1f',5)+oeil(12,-4,5.5,False,1,0)+l('M18 6 Q14 9 10 7','#a86a00',2.6),x,84+3*sin(t,.3))
    for i,(x,q) in enumerate(((236,8),(262,5),(206,6),(452,7),(284,4))):
        u=(t+i*.23)%1; s+=c(x+4*sin(u*1.0),214-190*u,q,'none',stroke='#d6f1ff',stroke_width=2.6,opacity=f'{min(1,5*u,5*(1-u)):.2f}')
    return s+titre(["Sous l'océan"],taille=46,fond='#053f73')
def engins(t):
    s=FOND('#ff5a4d')+c(352,118,118,'#ff7f73')+r(-10,224,500,60,0,'#8c2f2a')+r(-10,222,500,5,0,'#ffd7a0')
    d=(t*48)%48/1; s+=''.join(r(x*48-48+0,230,26,8,3,'#6b1f1c') for x in range(12)) if False else ''.join(r(-48+48*i+(-d),231,28,8,3,'#6b1f1c') for i in range(13))
    for i in range(3):
        u=(t+i/3)%1; s+=c(416-96*u,62-34*u,8+15*u,'#fff',opacity=f'{.95*(1-u)**.7:.2f}')
    # avion
    y=52+4*sin(t); s+=g(l('M-52 -4 H-150','#ffb3ab',3)+l('M-48 6 H-110','#ffb3ab',3)+e(0,0,44,13,'#ffd84d')+p('M-38 -3 L-52 -24 L-34 -24 L-22 -6Z','#f0a500')+p('M-6 3 L-30 26 L-14 26 L18 5Z','#f0a500')+p('M14 -10 Q22 -20 34 -8Z','#8ee3ff')+e(46,0,3,16 if int(t*N)%2 else 7,'#fff',opacity=.8),112,y,-4)
    b=1.2*sin(t*2) ; R=360*t
    s+=r(276,176,176,24,8,'#273c75')+r(284,98+b,70,86,8,'#2ecc71')+r(276,88+b,86,15,7,'#1f9d55')+r(297,114+b,42,34,7,'#c9f2ff')+l(f'M301 {142+b:.1f} L316 {118+b:.1f}','#fff',5,opacity=.8)
    s+=r(350,124+b,92,60,26,'#2ecc71')+r(370,124+b,9,60,0,'#ffd84d')+r(412,124+b,9,60,0,'#ffd84d')+p(f'M404 {126+b:.1f} L400 {82+b:.1f} H432 L428 {126+b:.1f}Z','#273c75')+r(394,74+b,44,13,6,'#ffd84d')+c(388,120+b,10,'#ffd84d')+c(446,154+b,11,'#fff6c8')+p('M446 186 L474 214 H438Z','#ffd84d')
    for x,q in((306,24),(364,18),(414,18)):
        s+=c(x,212 if q==18 else 206,q,'#1c2340')+c(x,212 if q==18 else 206,q*.62,'#ffd84d')+g(''.join(l(f'M0 0 L{q*.55*math.cos(k*math.pi/3):.1f} {q*.55*math.sin(k*math.pi/3):.1f}','#1c2340',3) for k in range(6)),x,212 if q==18 else 206,R)+c(x,212 if q==18 else 206,q*.2,'#1c2340')
    return s+titre(['Voitures, trains','et engins'],taille=38,fond='#4d0f0c')
def contes(t):
    s=FOND('#4b3bb8')+c(362,120,118,'#6353d2')
    for i,(x,y,q) in enumerate(((46,50,6),(110,86,5),(170,38,7),(226,92,5),(262,44,6),(462,60,6))): s+=eclat(x,y,q*(.6+.4*sin(t,i*.29)),'#cfc6ff')
    b=5*sin(t)
    for i in range(7):
        u=(t+i/7)%1; a=-1.0+i*.33; s+=eclat(362+90*u*math.sin(a),190-104*u,9*math.sin(math.pi*u),('#ffd84d','#7ff0d0','#ff9ed0')[i%3])
    # livre ouvert
    s+=p('M362 214 C336 194 292 190 262 198 V242 C292 234 336 238 362 254 C388 238 432 234 462 242 V198 C432 190 388 194 362 214Z','#c0392b',stroke='#c0392b',stroke_width=8,stroke_linejoin='round')+p('M362 208 C338 188 298 184 268 191 V232 C298 226 338 230 362 246Z','#fff7e3')+p('M362 208 C386 188 426 184 456 191 V232 C426 226 386 230 362 246Z','#ffe9bf')
    s+=''.join(l(f'M282 {203+10*i} Q318 {200+10*i} 346 {213+10*i}','#d9c49a',3) for i in range(3))+''.join(l(f'M442 {203+10*i} Q406 {200+10*i} 378 {213+10*i}','#d0b47c',3) for i in range(3))
    # chapeau
    s+=g(e(0,62,72,15,'#24186e')+p('M-46 60 C-34 20 -26 -20 6 -62 C14 -72 34 -66 30 -54 C22 -50 22 -40 26 -28 C34 4 42 34 46 60 Q0 76 -46 60Z','#3a2aa6')+p('M-46 60 Q0 76 46 60 L43 44 Q0 60 -42 44Z','#ffd84d')+etoile(-6,18,11,'#ffd84d')+etoile(14,-18,7,'#ffd84d')+etoile(20,30,6,'#ffd84d')+c(31,-60,6,'#ffd84d'),358,98+b,3*sin(t))
    return s+titre(['Contes','et sorciers'],fond='#1c1160')
def pirates(t):
    s=FOND('#ffc73a')+c(384,84,60,'#fff0b0')+e(96,58,38,13,'#fff')+e(112,49,22,14,'#fff')+e(222,36,28,10,'#fff')
    s+=e(66,206,72,24,'#7ac943')+l('M58 194 Q62 160 74 142','#a9643a',9)+''.join(l(f'M74 142 q{dx} {dy} {ex} {ey}','#2f9e3f',8) for dx,dy,ex,ey in((-20,-18,-38,-2),(-8,-24,-22,-30),(14,-22,30,-14),(20,-6,34,8)))
    a=4.5*sin(t); b=3*sin(t,.2)
    n=l('M-8 -112 V40','#7a4524',8)+l('M54 -78 V36','#7a4524',7)+p('M-58 -98 Q-8 -88 44 -98 Q54 -58 44 -18 Q-8 -8 -58 -18 Q-46 -58 -58 -98Z','#fff')+p('M-57 -70 Q-8 -60 48 -70 L49 -46 Q-8 -36 -52 -46Z','#e8453c')+p('M32 -68 Q56 -62 80 -68 Q86 -40 80 -12 Q56 -6 34 -12Z','#fff')
    n+=c(-6,-58,15,'#2b2140')+c(-6,-60,10.5,'#fff')+r(-11,-53,10,8,3,'#fff')+c(-10,-61,2.8,'#2b2140')+c(-2,-61,2.8,'#2b2140')
    n+=p(f'M-8 -112 Q8 {-122+5*sin(t):.1f} 26 {-112+5*sin(t):.1f} Q8 {-102+5*sin(t):.1f} -8 -96Z','#2b2140')
    n+=p('M-92 22 C-86 66 -56 84 -10 84 H40 C84 84 104 50 108 6 L84 6 L78 26 H-92Z','#9c5a30')+p('M-92 22 H78 L76 38 H-90Z','#c47a45')+''.join(c(x,56,8.5,'#ffd84d')+c(x,56,5,'#4a2612') for x in(-44,-10,24,58))
    s+=g(n,352,146+b,a)
    for y,f,d,k in((214,'#2fb6d8',0,1),(232,'#1593ba',.4,-1),(252,'#0d6f94',.2,1)): o=k*12*sin(t,d); s+=p(f'M{-60+o:.1f} {y} '+' '.join(f'q15 -11 30 0 t30 0' for _ in range(10))+' V290 H-60Z',f)
    return s+titre(['Pirates et','aventuriers'],fond='#0b3950')
def chansons(t):
    s=FOND('#e6399b')+c(362,122,118,'#f26bb6')
    for i in range(8): a=math.radians(i*45+22); s+=l(f'M{362+128*math.cos(a):.0f} {122+128*math.sin(a):.0f} L{362+(150+8*sin(t,i*.5))*math.cos(a):.0f} {122+(150+8*sin(t,i*.5))*math.sin(a):.0f}','#ffd84d',7)
    def note(x,y,q,f,a,double=False):
        n=e(-9,20,10,7.5,f,transform='rotate(-20 -9 20)')+l('M0 18 V-20',f,5)+(e(23,14,10,7.5,f,transform='rotate(-20 23 14)')+l('M32 12 V-26',f,5)+p('M-2 -22 L34 -29 V-17 L-2 -10Z',f) if double else p('M0 -22 C4 -8 20 -8 16 10 C16 -2 6 -4 0 -4Z',f)); return g(n,x,y,a,q)
    s+=note(70,62+5*sin(t),1.05,'#fff',8*sin(t),True)+note(178,54+5*sin(t,.4),.95,'#ffd84d',8*sin(t,.4))+note(246,104+5*sin(t,.7),.85,'#fff',8*sin(t,.7))+note(446,58+5*sin(t,.55),.9,'#fff',8*sin(t,.55))
    a=16+6*sin(t)
    m=p('M-17 34 L17 34 L11 128 Q0 136 -11 128Z','#2b2140')+r(-13,64,26,16,4,'#8f7bff')+c(0,68,3.6,'#fff')+c(0,-6,46,'#cfd6ea')+p('M-46 -6 a46 46 0 0 1 92 0Z','#e9edf8')+''.join(l(f'M{x} {-6-math.sqrt(max(0,46**2-x*x)):.1f} V{-6+math.sqrt(max(0,46**2-x*x)):.1f}','#b3bcd6',2) for x in(-30,-15,0,15,30))+''.join(l(f'M{-math.sqrt(46**2-y*y):.1f} {y-6} H{math.sqrt(46**2-y*y):.1f}','#b3bcd6',2) for y in(-30,-15,15,30))+r(-34,28,68,14,7,'#ffd84d')
    m+=oeil(-16,-12,10.5,.5<t<.64,1,1)+oeil(16,-12,10.5,.5<t<.64,-1,1)+p(f'M-14 8 Q0 {12} 14 8 Q12 {20+7*abs(sin(t)):.1f} 0 {20+7*abs(sin(t)):.1f} Q-12 {20+7*abs(sin(t)):.1f} -14 8Z','#8d1f52')+c(-31,6,5.5,'#ff9fc4')+c(31,6,5.5,'#ff9fc4')
    s+=g(m,366,94,a)
    return s+titre(['On chante !'],taille=48,fond='#6b0f45')
def noel(t):
    s=FOND('#c62839')+c(362,124,118,'#dc4a55')+p('M0 236 Q120 206 250 232 T490 222 V280 H0Z','#fff')+p('M0 252 Q140 232 300 250 T490 244 V280 H0Z','#dfeaf7')
    s+=r(350,206,24,32,4,'#8a4b27')
    for y,w,h,f in((132,88,86,'#148a4c'),(92,72,74,'#1aa35b'),(54,54,62,'#23bd6b')): s+=p(f'M362 {y-14} L{362+w} {y+h} Q362 {y+h+16} {362-w} {y+h}Z',f,stroke=f,stroke_width=7,stroke_linejoin='round')
    s+=l('M326 108 Q362 126 392 98 M306 158 Q362 184 414 146 M290 206 Q362 232 430 194','#ffd84d',4)
    B=((336,86),(376,102),(322,136),(360,146),(402,136),(300,190),(338,200),(384,196),(424,196)); F=('#ff5a5f','#ffd84d','#5bc8ff','#ff9ed0')
    for i,(x,y) in enumerate(B): v=(int(t*N)//5+i)%2; s+=c(x,y,8,F[i%4])+c(x-2.4,y-2.4,2.6,'#fff')+(c(x,y,13,F[i%4],opacity=.35) if v else '')
    s+=etoile(362,38,18*(1+.07*sin(t)),'#ffe14d',a=-90+5*sin(t))
    s+=r(420,204,46,38,5,'#5b6dfa')+r(438,204,10,38,0,'#fff')+r(416,196,54,12,4,'#7a89ff')+l('M443 196 C428 182 424 194 443 196 C462 194 458 182 443 196','#fff',5)
    s+=r(262,214,36,28,5,'#ffb61e')+r(275,214,9,28,0,'#e8453c')
    for i,(x,q,d) in enumerate(((28,4.5,0),(74,3.4,.35),(116,5,.7),(160,3.4,.15),(204,4.6,.5),(244,3.4,.85),(280,4.4,.25),(452,4.6,.6),(330,3.2,.45),(468,3.4,.1))): u=(t+d)%1; s+=c(x+5*sin(u),-8+286*u,q,'#fff')
    return s+titre(['Noël'],taille=60,fond='#5c0a16')
# --- Pour les grands : même trait, couleurs de nuit ---
def encore(t):      # case « Encore ! » : ce que l'enfant a déjà regardé (servie par nuvio-perso)
    b=2*sin(t); s=FOND('#19b3c4')+c(362,130,118,'#4fcbd8')+e(365,268,170,40,'#0d8392')
    for x,y,q in((58,58,7),(120,34,5),(196,74,6)): s+=c(x,y,q,'#8fe0e8')
    for i in range(5):      # le pop-corn saute
        u=(t+i/5)%1; x=330+18*i+(i-2)*22*u; y=112-78*math.sin(math.pi*u); q=9+2*(i%2); s+=c(x-q*.6,y,q*.75,'#fff3c9')+c(x+q*.6,y,q*.75,'#fff3c9')+c(x,y-q*.6,q*.75,'#fffbe8')+c(x,y+q*.3,q*.6,'#ffd97a')
    for i,x in enumerate((312,334,356,378,400,414)): s+=c(x,118+b+(4 if i%2 else -3),16,'#fff3c9' if i%2 else '#fffbe8')
    B=f'M298 {122+b:.1f} H428 L412 236 H314Z'; s+=p(B,'#fff')+''.join(p(f'M{298+x0} {122+b:.1f} H{298+x0+22} L{314+x0*.754+16.6:.1f} 236 H{314+x0*.754:.1f}Z','#e8453c') for x0 in(0,43.3,86.6))+l(f'M298 {122+b:.1f} H428','#c42f2f',8)
    s+=e(363,180+b*.5,38,30,'#fff')+oeil(349,174+b*.5,10,.5<t<.65,1,1)+oeil(377,174+b*.5,10,.5<t<.65,-1,1)+l(f'M350 {191+b*.5:.1f} Q363 {203+b*.5:.1f} 376 {191+b*.5:.1f}','#2b2140',4)+c(334,188+b*.5,5,'#ffb3b3')+c(392,188+b*.5,5,'#ffb3b3')
    return s+titre(['Encore !'],taille=50,fond='#06444c')
def frissons(t):
    s=FOND('#37236b')+c(384,86,58,'#ffe9a8')+c(366,72,9,'#f6d98a')+c(402,102,12,'#f6d98a')+c(398,66,6,'#f6d98a')+p('M170 280 Q300 196 490 226 V280Z','#1b1040')
    s+=p('M286 232 V150 L276 150 L322 104 L332 114 V96 H346 V126 L368 150 H358 V232Z','#24154f')+p('M352 232 V172 L344 172 L380 138 L416 172 H408 V232Z','#1f1246')+''.join(r(x,y,15,20,7,'#ffc73a') for x,y in((300,164),(330,164),(372,184)))+p('M312 232 V212 a12 12 0 0 1 24 0 V232Z','#ffc73a')
    for x,y,q in((240,64,1.1),(300,46,.7),(446,142,.8)): s+=g(p('M0 6 C-6 -4 -14 -8 -30 -10 C-24 -2 -26 6 -22 12 C-14 6 -10 10 0 16 C10 10 14 6 22 12 C26 6 24 -2 30 -10 C14 -8 6 -4 0 6Z','#120a2c')+c(0,4,7,'#120a2c')+p('M-6 0 L-6 -9 L-1 -3Z M6 0 L6 -9 L1 -3Z','#120a2c')+c(-2.6,3,1.6,'#ffc73a')+c(2.6,3,1.6,'#ffc73a'),x,y,0,q)
    s+=g(p('M-24 34 V0 C-24 -30 24 -30 24 0 V34 L16 26 L8 34 L0 26 L-8 34 L-16 26Z','#f3f0ff')+oeil(-8,-2,6,False,0,1)+oeil(9,-2,6,False,0,1)+e(0,12,5,6,'#37236b')+c(-15,8,3.4,'#ffb3c8')+c(16,8,3.4,'#ffb3c8'),448,206,6,1.15)
    return s+titre(['Petits','frissons'],taille=46,fond='#130a30')
def aventures(t):
    s=FOND('#0f6f78')+c(96,66,34,'#ffd27a')+e(196,52,30,10,'#2b8a92')+e(210,45,18,10,'#2b8a92')+p('M150 280 L262 116 L318 190 L372 104 L490 270 V280Z','#0b4f5c')+p('M262 116 L286 148 L270 158 L258 146 L244 156 L238 151Z M372 104 L398 140 L380 150 L368 138 L354 148 L347 143Z','#e8fbff')+p('M200 280 Q330 196 490 236 V280Z','#083a47')
    s+=l('M250 262 Q300 236 352 244 T452 214','#ffd27a',5,stroke_dasharray='2 13')
    R=54; s+=c(394,170,R+9,'#5b2f12')+c(394,170,R,'#ffb61e')+c(394,170,R-12,'#fff6dc')+''.join(l(f'M{394+34*math.cos(a):.1f} {170+34*math.sin(a):.1f} L{394+40*math.cos(a):.1f} {170+40*math.sin(a):.1f}','#5b2f12',5) for a in(0,math.pi/2,math.pi,3*math.pi/2))+g(p('M0 -34 L11 0 H-11Z','#e8362a')+p('M0 34 L11 0 H-11Z','#273c75')+c(0,0,5.5,'#fff'),394,170,38)
    return s+titre(['Grandes','aventures'],taille=44,fond='#042a33')
def humour(t):
    s=FOND('#d9480f')+''.join(p(f'M366 128 L{366+420*math.cos(math.radians(a-7)):.0f} {128+420*math.sin(math.radians(a-7)):.0f} L{366+420*math.cos(math.radians(a+7)):.0f} {128+420*math.sin(math.radians(a+7)):.0f}Z','#ec6a1e') for a in range(0,360,30))
    s+=c(366,128,88,'#ffd43b')+c(366,128,88,'none',stroke='#f0a500',stroke_width=6)+l('M314 106 Q330 86 346 106 M386 106 Q402 86 418 106','#5b2f12',10)+p('M312 134 H420 Q416 196 366 196 Q316 196 312 134Z','#8d1f2b')+p('M320 136 H412 L408 150 H324Z','#fff')+e(366,182,28,13,'#ff7d8c')
    s+=e(296,140,11,16,'#4fc3f7',transform='rotate(24 296 140)')+e(436,140,11,16,'#4fc3f7',transform='rotate(-24 436 140)')
    for x,y,k,a in((66,66,'HA',-14),(170,50,'HA',9),(236,112,'HA',-6)): s+=f'<text x="{x}" y="{y}" font-family="Comic Relief" font-weight="700" font-size="38" fill="#ffd9b8" stroke="#ffd9b8" stroke-width="3" stroke-linejoin="round" text-anchor="middle" transform="rotate({a} {x} {y})">{k}</text>'
    return s+titre(['Humour','et séries'],taille=46,fond='#5c1a02')
MONDES=dict(encore=encore,dragons=dragons,jouets=jouets,animaux=animaux,minions=minions,princesses=princesses,heros=heros,compagnons=compagnons,ocean=ocean,engins=engins,contes=contes,pirates=pirates,chansons=chansons,noel=noel)
GRANDS=dict(frissons=frissons,aventures=aventures,humour=humour)
# --- Mes univers : le nom en grand sur un décor abstrait ---
def nom(t,taille,f,y=135): return titre(t if isinstance(t,list) else [t],y=y+taille*.34-(taille*.51 if isinstance(t,list) and len(t)>1 else 0),taille=taille,x=240,fond=f,ancre='middle')
def hasard(n,g0=7):
    a=g0
    for _ in range(n): a=(a*1103515245+12345)%2**31; yield a/2**31
def feux(b,F): return FOND(b)+''.join(''.join(l(f'M{x+q*.35*math.cos(i*math.pi/6):.1f} {y+q*.35*math.sin(i*math.pi/6):.1f} L{x+q*math.cos(i*math.pi/6):.1f} {y+q*math.sin(i*math.pi/6):.1f}',F[k%len(F)],5)+c(x+q*1.22*math.cos(i*math.pi/6),y+q*1.22*math.sin(i*math.pi/6),3.4,F[(k+1)%len(F)]) for i in range(12)) for k,(x,y,q) in enumerate(((74,66,42),(406,58,46),(238,28,26),(52,222,34),(436,218,38),(250,246,26))))
def bulles(b,F,n=34,g0=7):
    h=list(hasard(4*n,g0)); return FOND(b)+''.join(c(480*h[4*i],270*h[4*i+1],10+30*h[4*i+2],F[int(h[4*i+3]*len(F))%len(F)],opacity=.75) for i in range(n))
def vagues(F): return FOND(F[0])+''.join(p(f'M-20 {34+44*i} '+' '.join('q30 -30 60 0 t60 0' for _ in range(5))+' V300 H-20Z',f) for i,f in enumerate(F[1:]))
def rayons(b,f,x=240,y=135,n=18): return FOND(b)+''.join(p(f'M{x} {y} L{x+600*math.cos(2*math.pi*(i-.25)/n):.0f} {y+600*math.sin(2*math.pi*(i-.25)/n):.0f} L{x+600*math.cos(2*math.pi*(i+.25)/n):.0f} {y+600*math.sin(2*math.pi*(i+.25)/n):.0f}Z',f) for i in range(n))
def feuilles(b,F): h=list(hasard(200,11)); return FOND(b)+''.join(g(p('M0 -26 C18 -12 18 12 0 26 C-18 12 -18 -12 0 -26Z',F[i%len(F)])+l('M0 -16 V22',b,2.5),480*h[4*i],270*h[4*i+1],360*h[4*i+2],.7+.7*h[4*i+3]) for i in range(40))
def mosaique(F,u=30): h=list(hasard(200,5)); return ''.join(r(u*x,u*y,u+.6,u+.6,0,F[int(h[(x+16*y)%200]*len(F))%len(F)]) for x in range(16) for y in range(9))
def zigzag(b,F): return FOND(b)+''.join(l('M-20 %d '%(20+38*i)+' '.join(f'l30 {-24 if j%2 else 24}' for j in range(18)),F[i%len(F)],11) for i in range(8))
def trame(b,f,b2): return FOND(b)+p('M0 270 L480 0 V270Z',b2)+''.join(c(x*24+(12 if y%2 else 0),y*20,1.5+6*(1-(x*24)/500),f) for x in range(21) for y in range(15))+p('M30 20 h84 a14 14 0 0 1 14 14 v22 a14 14 0 0 1 -14 14 h-40 l-20 20 l2 -20 h-26 a14 14 0 0 1 -14 -14 v-22 a14 14 0 0 1 14 -14Z','#fff')+c(48,45,5,'#0d86a6')+c(72,45,5,'#0d86a6')+c(96,45,5,'#0d86a6')+etoile(404,210,46,'#fff',11,.72)+etoile(404,210,33,'#ff4d4d',11,.72)
def pate(b,F): h=list(hasard(200,3)); return FOND(b)+''.join(p('M-30 0 C-34 -26 -6 -36 10 -28 C32 -28 38 -4 30 12 C24 32 -4 34 -16 26 C-30 24 -32 12 -30 0Z',F[i%len(F)],transform=f'translate({480*h[3*i]:.0f} {270*h[3*i+1]:.0f}) rotate({360*h[3*i+2]:.0f}) scale({.7+.8*h[3*i+2]:.2f})') for i in range(30))
def lampe(b): return FOND(b)+p('M36 236 L500 20 V270 H230Z','#f7d154',opacity=.9)+p('M36 236 L500 80 V250Z','#ffe58a')+g(r(-26,-12,48,24,6,'#ff7a1a')+r(18,-18,16,36,5,'#ffb066'),44,232,-22)+''.join(g(e(0,6,11,9,f)+c(-12,-5,4.6,f)+c(-4.5,-11,4.6,f)+c(4.5,-11,4.6,f)+c(12,-5,4.6,f),x,y,a,1.1) for x,y,a,f in((62,60,-20,'#6b41a8'),(138,36,10,'#6b41a8'),(220,54,-10,'#6b41a8'),(330,226,60,'#e0a92e'),(402,214,75,'#e0a92e'),(452,170,60,'#e0a92e')))
def coeurs(b,F):
    h=list(hasard(200,9)); return FOND(b)+''.join(p('M0 20 C-34 -4 -22 -28 0 -12 C22 -28 34 -4 0 20Z',F[i%len(F)],transform=f'translate({480*h[4*i]:.0f} {270*h[4*i+1]:.0f}) rotate({50*h[4*i+2]-25:.0f}) scale({.5+.9*h[4*i+3]:.2f})') for i in range(26))+''.join(eclat(480*h[100+2*i],270*h[101+2*i],9,'#fff') for i in range(12))
UNIVERS={
 'disney':lambda t:feux('#1b2a78',('#ffd84d','#ff8ac2','#7fd8ff'))+nom('Disney',88,'#0c1443'),
 'pixar':lambda t:bulles('#2ea7e0',('#6cc7ef','#ffe066','#ff8a5c','#8fe3b0'),30,21)+nom('Pixar',92,'#0a4a78'),
 'dreamworks':lambda t:vagues(('#7b4fd0','#6a3fc0','#5730ab','#452495','#351a7d','#28126a'))+''.join(etoile(x,y,q,'#ffe066') for x,y,q in((60,40,9),(150,24,6),(330,30,7),(428,56,10),(240,46,5)))+nom('DreamWorks',66,'#1a0b4a'),
 'illumination':lambda t:rayons('#ffc400','#ffdb4d')+c(240,135,96,'#ffe88a')+nom('Illumination',66,'#6b4700'),
 'ghibli':lambda t:feuilles('#3b8f5a',('#4fa86e','#6fc083','#2f7a4a','#93d49b'))+nom(['Studio','Ghibli'],72,'#123d24'),
 'lego':lambda t:mosaique(('#e3262e','#e3262e','#ffcf1a','#1f74d1','#21a04a','#ff8a1f'))+nom('LEGO',104,'#3b0508'),
 'pokemon':lambda t:zigzag('#2f6fe0',('#4f8bf2','#ffd83a','#3d7cea','#ff5b5b'))+nom('Pokémon',82,'#10285e'),
 'bd':lambda t:trame('#17a8c9','#0d86a6','#33c3de')+nom(['Héros','de BD'],74,'#06364a'),
 'aardman':lambda t:pate('#d97a34',('#e8955a','#c4622a','#8db255','#f2b27c','#6f9444'))+nom('Aardman',80,'#4c2208'),
 'scooby':lambda t:lampe('#4a2a86')+nom('Scooby-Doo',72,'#22104a'),
 'barbie':lambda t:coeurs('#f0479a',('#ff7fbd','#ff9fce','#d92e82'))+nom('Barbie',92,'#7a0c45')}
# --- Mes chaînes : un petit téléviseur aux couleurs de la chaîne ---
def tele(L,b,b2,ecran,pied,taille,f='#14142b'):
    h=list(hasard(80,len(''.join(L))+17)); s=FOND(b)+''.join(c(480*h[3*i],270*h[3*i+1],8+26*h[3*i+2],b2) for i in range(18))
    s+=l('M240 46 L196 14 M240 46 L284 14',pied,7)+c(194,12,8,pied)+c(286,12,8,pied)+l('M138 236 L122 258 M342 236 L358 258',pied,11)
    s+=r(58,42,364,196,32,pied)+r(74,58,332,164,22,ecran)+p('M74 100 V80 a22 22 0 0 1 22 -22 H250 L150 222 H96 a22 22 0 0 1 -22 -22Z','#fff',opacity=.09)
    return s+nom(L if len(L)>1 else L[0],taille,f,140)
CHAINES={
 'sur-disney':lambda t:tele(['Disney+'],'#5fb4ff','#86c8ff','#12308f','#ffd84d',73,'#08184f'),
 'sur-netflix':lambda t:tele(['Netflix'],'#8e1420','#a72430','#2a0a0f','#ff6b5e',80,'#160406'),
 'sur-prime':lambda t:tele(['Prime','Video'],'#0b8fd0','#35a8e0','#0a2d52','#9fe3ff',68,'#04182e'),
 'sur-canal':lambda t:tele(['Canal+'],'#4a4f5c','#5d6371','#15171d','#e8ebf2',84,'#050608'),
 'sur-francetv':lambda t:tele(['france.tv'],'#ff9f1c','#ffb54d','#0d3b8c','#fff0d1',61,'#061c47'),
 'sur-tf1':lambda t:tele(['TF1+'],'#2456d6','#3f6ee6','#0c1f63','#ff5a5f',96,'#050e33'),
 'sur-m6':lambda t:tele(['M6+','et Gulli'],'#37b24d','#5cc76e','#124d2a','#ffe066',62,'#062614'),
 'sur-hbo':lambda t:tele(['HBO Max'],'#7a3fe0','#9159ec','#24104f','#d6bcff',61,'#120629'),
 'sur-paramount':lambda t:tele(['Paramount+'],'#19b5c9','#46c8d8','#0b3a66','#fff',50,'#051d36'),
 'sur-apple':lambda t:tele(['Apple TV+'],'#c9d1dc','#dbe1e9','#3a4150','#8a94a6',55,'#171b24')}
# --- profil d'adulte partagé avec un enfant : cases sans personnage connu, mêmes couleurs vives ---
def visage(x,y,q=1,joue='#ff9db3'): return oeil(x-20*q,y,9*q)+oeil(x+20*q,y,9*q)+c(x-34*q,y+15*q,6*q,joue)+c(x+34*q,y+15*q,6*q,joue)+l(f'M{x-13*q:.1f} {y+17*q:.1f} Q{x} {y+31*q:.1f} {x+13*q:.1f} {y+17*q:.1f}','#2b2140',4*q)
def esprit(t):
    s=FOND('#ff7a59')+c(362,122,118,'#ff9b80')+e(360,276,210,46,'#d9533a')
    for x,y,q in((52,50,10),(140,82,8),(212,36,9)): s+=etoile(x,y,q,'#ffd9a0')
    coeur=lambda f:p('M0 46 C-74 -4 -52 -62 0 -30 C52 -62 74 -4 0 46Z',f,stroke=f,stroke_width=8,stroke_linejoin='round')
    s+=g(coeur('#ffd84d'),312,150,-14,1.12)+g(visage(0,-6,.86,'#ffb03a'),312,150,-14)+g(coeur('#ff5fa2'),412,138,13,1.0)+g(visage(0,-6,.8,'#ff9fce'),412,138,13)
    return s+''.join(eclat(x,y,9) for x,y in((362,50),(290,70),(456,66)))+titre(['Dans le','même esprit'],fond='#6b1d0c')
def mieux(t):
    s=FOND('#3d6bff')+c(362,124,118,'#6189ff')+e(360,276,210,46,'#2648c4')
    for x,y,q in((56,48,10),(150,78,8),(222,34,9)): s+=etoile(x,y,q,'#a9c0ff')
    s+=l('M306 92 C262 88 268 150 322 152 M418 92 C462 88 456 150 402 152','#f5a800',13)+p('M300 70 H424 C424 140 402 176 362 178 C322 176 300 140 300 70Z','#ffd03a')+r(292,60,140,20,10,'#ffe27a')+r(351,174,22,30,4,'#f5a800')+r(318,200,88,22,9,'#8a4b1f')+r(330,192,64,14,6,'#f5a800')
    return s+visage(362,112,1,'#ffad4d')+etoile(362,36,17,'#fff')+''.join(eclat(x,y,9) for x,y in((288,46),(444,50),(456,172)))+titre(['Le meilleur'],fond='#0d1f66')
def une(t):
    s=FOND('#8a4fe0')+c(364,126,118,'#a873ef')+e(360,276,210,46,'#6430b5')
    for x,y,q in((52,52,10),(144,84,8),(214,38,9)): s+=etoile(x,y,q,'#cfb0ff')
    s+=l('M340 60 L316 28 M390 60 L414 28','#ff8a3d',8)+c(315,26,9,'#ffd84d')+c(415,26,9,'#ffd84d')+r(280,58,168,130,26,'#ff8a3d')+r(296,74,136,98,16,'#fff3d6')+r(310,186,20,26,8,'#d9651d')+r(398,186,20,26,8,'#d9651d')
    return s+visage(364,112,1.15)+titre(['À la une'],fond='#2a0c5c')
def petits(t):
    s=FOND('#6fd3f2')+c(362,126,118,'#a3e5f8')+e(120,278,250,40,'#48b06a')+e(400,274,190,42,'#48b06a')
    for x,y in((52,56),(146,36),(222,80)): s+=e(x,y,27,10,'#d6f4fc')+e(x+12,y-6,16,10,'#d6f4fc')
    s+=e(338,234,15,8,'#ff8a1f')+e(384,234,15,8,'#ff8a1f')+e(362,184,64,52,'#ffd43a')+g(e(0,0,20,30,'#f5b800'),306,180,28)+g(e(0,0,20,30,'#f5b800'),418,180,-28)+c(362,104,50,'#ffd43a')+l('M362 56 C358 42 346 40 344 30 M364 55 C366 42 376 40 380 32','#f5b800',7)
    return s+oeil(342,98,10)+oeil(382,98,10)+c(326,116,7,'#ffa94d')+c(398,116,7,'#ffa94d')+p('M346 112 Q362 102 378 112 Q362 132 346 112Z','#ff8a1f',stroke='#ff8a1f',stroke_width=4,stroke_linejoin='round')+titre(['Pour','les petits'],fond='#0c4a63')
FAMILLE={'da-esprit':esprit,'da-mieux':mieux,'da-une':une,'da-petits':petits}
# --- « Selon l'âge » : un gâteau et autant de bougies que d'années, lisible sans savoir lire ---
def gateau(n,fond,halo,sol,pate,creme,encre):
    s=FOND(fond)+c(356,120,122,halo)+e(356,278,214,48,sol)
    for x,y,q,f in((50,48,8,'#ffd84d'),(96,92,6,'#fff'),(150,38,7,'#ff8fb8'),(206,78,6,'#ffd84d'),(238,34,5,'#fff')): s+=c(x,y,q,f)
    pas=min(30,164/max(1,n-1)); x0=356-pas*(n-1)/2
    for i in range(n):
        x=x0+pas*i; s+=r(x-5,58,10,42,4,('#ff5fa2','#4f8df5','#ffd84d','#39c08f')[i%4])+p(f'M{x:.1f} 30 C{x+11:.1f} 44 {x+8:.1f} 56 {x:.1f} 56 C{x-8:.1f} 56 {x-11:.1f} 44 {x:.1f} 30Z','#ffb03a')+e(x,49,3.4,5.5,'#fff3b0')
    s+=e(356,226,124,15,'#ffffff',opacity='.55')+r(260,98,192,124,26,pate)+p('M260 124 Q260 96 288 96 H424 Q452 96 452 124 V132 Q440 154 428 134 Q414 160 398 136 Q382 166 364 136 Q346 160 332 136 Q316 158 302 134 Q286 154 272 136 Q262 146 260 132Z',creme)
    return s+visage(356,172,1.1)+titre([f'Dès {n} ans'],fond=encre)
AGES={'age-3':lambda t:gateau(3,'#ff8fb8','#ffb3cf','#e56a99','#ffb77a','#fff6e6','#6b1238'),'age-5':lambda t:gateau(5,'#2bb8a8','#5fd0c3','#178a7d','#ff9f6b','#ffe27a','#06423f'),'age-7':lambda t:gateau(7,'#4a5de0','#7485f0','#3243b8','#8a5a3c','#ff9fce','#101a5e')}
# --- rendu ---
def rendre(svg):      # dessiné en double taille puis réduit : contours nets
    b=subprocess.run(['rsvg-convert','-z','2'],input=page(svg).encode(),capture_output=True,check=True).stdout; return Image.open(io.BytesIO(b)).convert('RGB').resize((480,270),Image.LANCZOS)
def couverture(im,k):
    for q in(90,86,82,76,70,62,54):
        b=io.BytesIO(); im.save(b,'WEBP',quality=q,method=6)
        if b.tell()<=15000: break
    open(os.path.join(ICI,k+'.webp'),'wb').write(b.getvalue()); return b.tell()
def animation(L,k):
    for n in(96,80,64,48,36):
        P=Image.new('RGB',(480,270*len(L))); [P.paste(i,(0,270*j)) for j,i in enumerate(L)]; pal=P.quantize(n,Image.MEDIANCUT,dither=Image.NONE)
        A=[np.array(i.quantize(palette=pal,dither=Image.NONE)) for i in L]; F=[]
        for j,a in enumerate(A):      # seuls les points qui changent sont écrits ; le reste est transparent
            a=a.copy(); 
            if j: a[A[j]==A[j-1]]=n
            i=Image.fromarray(a,'P'); i.putpalette(pal.getpalette()[:3*n]+[255,0,255]); F.append(i)
        b=io.BytesIO(); F[0].save(b,'GIF',save_all=True,append_images=F[1:],duration=DUREE,loop=0,transparency=n,disposal=1,optimize=False)
        if b.tell()<=150000: break
    open(os.path.join(ICI,k+'.gif'),'wb').write(b.getvalue()); return b.tell(),n
if __name__=='__main__':
    os.makedirs(ICI,exist_ok=True); seuls=set(sys.argv[1:])
    for k,f in(MONDES|GRANDS|UNIVERS|CHAINES|FAMILLE|AGES).items():
        if seuls and k not in seuls: continue
        im=rendre(f(0)); w=couverture(im,k); a=animation([im]+[rendre(f(i/N)) for i in range(1,N)],k) if k in MONDES else ''; print(k,w,a,flush=True)
