"""El pueblo de la cabecera, vestido de Navidad del 8 de diciembre al 6 de enero.

Se enciende y se apaga solo, cada año, con la fecha de quien visita la web: no hay que volver a publicar.
Para verlo fuera de fechas: ?navidad=1 (o ?navidad=MMDD, p. ej. ?navidad=0105 para la víspera de Reyes); ?navidad=0 lo quita.
"""


def _cubierta(ax, ay, izq, der, base, t=.56) -> str:
    """Nieve sobre un tejado a dos aguas: sigue las dos vertientes y cuelga en ondas."""
    x1, x2 = ax + (izq - ax) * t, ax + (der - ax) * t
    y = ay + (base - ay) * t
    n = max(3, round((x2 - x1) / 11))
    paso = (x2 - x1) / n
    ondas = "".join(f"q{-paso / 2:.1f} {(7, 3.5, 5.5)[i % 3]} {-paso:.1f} 0" for i in range(n))
    return f'<path class="nv-nieve nv-borde" d="M{x1:.1f} {y:.1f}L{ax} {ay - 1}L{x2:.1f} {y:.1f}{ondas}Z"/>'


def _copa(cx, cy, r) -> str:
    """Nieve sobre la copa redonda de un árbol."""
    a, b = r * .92, r * .39
    return (f'<path class="nv-nieve" d="M{cx - a:.1f} {cy - b:.1f}A{r} {r} 0 0 1 {cx + a:.1f} {cy - b:.1f}'
            f'q{-a / 2:.1f} {r * .45:.1f} {-a:.1f} {r * .1:.1f}q{-a / 2:.1f} {r * .4:.1f} {-a:.1f} {-r * .1:.1f}Z"/>')


def _guirnalda(p0, p1, p2, n, fase=0) -> str:
    """Tira de luces que cuelga entre dos puntos (curva cuadrática)."""
    luces = ""
    for i in range(n):
        t = (i + .5) / n
        x, y = (((1 - t) ** 2) * p0[k] + 2 * t * (1 - t) * p1[k] + t * t * p2[k] for k in (0, 1))
        luces += _luz(x, y + 2.6, i + fase)
    return f'<path class="nv-cable" d="M{p0[0]} {p0[1]}Q{p1[0]} {p1[1]} {p2[0]} {p2[1]}"/>{luces}'


def _luz(x, y, i, r=2.3) -> str:
    return (f'<g class="nv-luz l{i % 4}"><circle class="halo" cx="{x:.1f}" cy="{y:.1f}" r="{r * 2.6:.1f}"/>'
            f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r}"/></g>')


def _abeto() -> str:
    pisos = ""
    for ancho, arriba, abajo in ((30, -46, -8), (24, -66, -30), (17, -84, -52)):
        pisos += (f'<path class="nv-abeto" d="M0 {arriba}L{ancho} {abajo}Q{ancho / 2} {abajo + 6} 0 {abajo + 2}'
                  f'Q{-ancho / 2} {abajo + 6} {-ancho} {abajo}Z"/>'
                  f'<path class="nv-nieve" d="M{ancho} {abajo}Q{ancho / 2} {abajo + 6} 0 {abajo + 2}Q{-ancho / 2} {abajo + 6} {-ancho} {abajo}'
                  f'Q{-ancho / 2} {abajo + 1} 0 {abajo - 2.5}Q{ancho / 2} {abajo + 1} {ancho} {abajo}Z"/>')
    luces = "".join(_luz(x, y, i, 2.1) for i, (x, y) in enumerate(
        ((-17, -15), (-6, -12), (6, -14), (17, -16), (-12, -26), (1, -24), (11, -28), (-10, -40), (3, -38), (10, -45),
         (-5, -51), (-4, -62), (5, -59), (0, -72))))
    return (f'<g transform="translate(655 250)"><ellipse class="nv-sombra" cx="0" cy="1" rx="34" ry="5"/>'
            f'<rect class="tronco" x="-4" y="-8" width="8" height="9"/>{pisos}{luces}'
            '<path class="nv-estrella" d="M0-97l3.1 7 7.6.8-5.7 5.1 1.6 7.5L0-80.5l-6.6 3.9 1.6-7.5-5.7-5.1 7.6-.8z"/>'
            '<g class="nv-regalos"><rect x="16" y="-10" width="14" height="11" fill="#b8322a"/><path d="M23-10v11M16-4.5h14" stroke="#f6d488"/>'
            '<rect x="28" y="-6" width="10" height="7" fill="#2f6f6a"/><path d="M33-6v7" stroke="#fff"/>'
            '<rect x="-31" y="-8" width="12" height="9" fill="#d9a032"/><path d="M-25-8v9" stroke="#a8322a"/></g></g>')


_MUNECO = ('<g transform="translate(884 240)"><ellipse class="nv-sombra" cx="0" cy="1" rx="17" ry="3.5"/>'
           '<path d="M-10-19l-11-7m3 2l-2-5M10-19l11-8m-3 2l4-4" stroke="#6b4a32" stroke-width="1.6" fill="none" stroke-linecap="round"/>'
           '<circle class="nv-bola" cx="0" cy="-10" r="12"/><circle class="nv-bola" cx="0" cy="-28" r="8.5"/>'
           '<path d="M-7.500-22.500q7.500 4 15 0l0 4q-7.500 4-15 0z" fill="#b8322a"/><path d="M3-20l5 11-4.500 1.500-3.500-11z" fill="#9c2a23"/>'
           '<path d="M-8.500-34.500h17v2.500h-17zM-5.500-44h11v10h-11z" fill="#3a2f33"/><path d="M-5.500-37h11v2.500h-11z" fill="#b8322a"/>'
           '<circle cx="-3" cy="-29.500" r="1.100" fill="#2a2621"/><circle cx="3.500" cy="-29.500" r="1.100" fill="#2a2621"/>'
           '<path d="M0-27.500l8 1.500-8 1.300z" fill="#e07a2c"/><circle cx="0" cy="-12" r="1.100" fill="#2a2621"/><circle cx="0" cy="-7" r="1.100" fill="#2a2621"/></g>')


def _rey(manto, piel, barba, corona="#e9b949") -> str:
    """Un Rey Mago en su camello, mirando a la derecha (hacia el pueblo)."""
    return (f'<g class="nv-rey"><ellipse class="nv-sombra" cx="19" cy="0" rx="20" ry="2.500"/>'
            '<path class="nv-camello" d="M4-14C2-10 3-7 2-4M4-14C4-22 9-25 14-24C17-31 24-31 27-24C30-23 32-23 34-25C36-29 36-33 38-36'
            'C40-39 45-38.500 47-36L47-33.500C44-33 42-33 41.500-31C40.500-25 39-18 33-15L34 0H31L29.500-13H27.500L26 0H23L23.500-13H14L15 0H12'
            'L10.500-12L7 0H4L6-13Z"/><path class="nv-camello" d="M39-37l-1-3 3 2z"/>'
            f'<path d="M13-23q7 4 15 0l1 7q-8 3-17 0z" fill="{corona}"/>'
            f'<path d="M14.500-22C15-31 17-37 20.500-38C25-37 27-30 27-22Q20-19 14.500-22Z" fill="{manto}"/>'
            f'<path d="M22-32l9 3-1 2.500-9-1z" fill="{manto}"/><rect x="29.500" y="-32" width="4.500" height="4.500" rx=".8" fill="{corona}"/>'
            f'<circle cx="21" cy="-41" r="3.700" fill="{piel}"/><path d="M19.500-40q2.500 1 5.200 0-.4 5-3 5.200-2-.6-2.200-5.200z" fill="{barba}"/>'
            f'<path d="M17-43.500l-.6-5 2.300 2 2-3 2.200 3 2.300-2-.6 5z" fill="{corona}"/></g>')


# --- piezas que web.py coloca, cada una a su profundidad, dentro del dibujo
CIELO = ('<g class="navidad nv-belen" transform="translate(0 -32)"><path d="M596 112L480 97 592 107Z" fill="url(#nv-cola)"/>'
         '<circle cx="600" cy="110" r="15" fill="#ffe9a8" opacity=".22"/>'
         '<path d="M600 96l2.600 11.400 11.400 2.600-11.400 2.600-2.600 11.400-2.600-11.400-11.400-2.600 11.400-2.600z" fill="#fff0bd"/></g>'
         '<defs><linearGradient id="nv-cola"><stop offset="0" stop-color="#ffe9a8" stop-opacity="0"/>'
         '<stop offset="1" stop-color="#ffe9a8" stop-opacity=".75"/></linearGradient></defs>')

PUEBLO = '<g class="navidad">' + "".join((
    _cubierta(137, -14, 114, 160, 22, .6), _cubierta(199, 40, 150, 248, 72), _cubierta(35, 52, -6, 76, 82),
    _cubierta(91, 74, 58, 124, 98), _cubierta(282, 64, 244, 320, 90), _cubierta(342, 82, 314, 370, 102),
    _cubierta(-37, 86, -74, 0, 106),
    '<rect class="nv-nieve" x="294" y="48" width="18" height="4.500" rx="2.200"/>',
    _copa(-112, 110, 12), _copa(-80, 110, 12), _copa(-96, 86, 13), _copa(375, 108, 13), _copa(409, 108, 13), _copa(392, 80, 14),
    # corona en la puerta de la iglesia
    '<circle cx="198" cy="106" r="4" fill="none" stroke="#3f7a3a" stroke-width="2.600"/><path d="M198 109.500l-3.200 3 .4-3.600zm0 0l3.200 3-.4-3.600z" fill="#d23a30"/>',
    _guirnalda((118, 24), (84, 66), (35, 53), 8), _guirnalda((156, 24), (214, 56), (282, 65), 11, 1),
    _guirnalda((282, 65), (318, 92), (342, 83), 5, 2),
)) + '</g>'

SUELO = ('<g class="navidad"><path class="nv-brillo" d="M0 260C240 225 420 262 640 238C860 214 1040 262 1240 236C1330 225 1400 232 1440 228"/>'
         + _copa(118, 252, 13) + _copa(1328, 250, 13) + _abeto() + _MUNECO
         + '<g class="nv-reyes">' + _rey("#8c2f39", "#f0c9a4", "#f2efe8") + _rey("#2f6f6a", "#e3b088", "#9a5a2c")
         + _rey("#6a3f86", "#7a4a2e", "#2a2020") + '</g></g>')

# la nieve que cae va en dos capas (cerca y lejos), por delante del dibujo y por detrás del texto
NIEVE = '<div class="navidad nv-cae" aria-hidden="true"><i></i><i></i></div>'


def _copos(ancho, alto, copos) -> str:
    return ",".join(f"radial-gradient(circle {r}px at {x}px {y}px,#fff 55%,transparent)" for x, y, r in copos) + \
        f";background-size:{ancho}px {alto}px"


CSS = r"""
/* ---- Navidad (del 8 de diciembre al 6 de enero; data-navidad lo pone el script) ---- */
.con-dibujo .navidad{display:none}
.con-dibujo[data-navidad] .navidad{display:inline}
.cabecera.con-dibujo[data-navidad]{--nv:#fff;--nv-sombra:#b9cbdc;--nv-abeto:#2f6240;--nv-camello:#a97c50;
  --colina1:#d3e0ea;--colina2:#e6eef4;--colina3:#f8fbfd;--montana:#b3c4d6;--arbol:#4d6f56;--camino:#d9cdb6}
.cabecera.con-dibujo[data-navidad][data-momento="dia"]{--cielo-1:#8fbbd9;--cielo-2:#d3e4ee}
.cabecera.con-dibujo[data-navidad][data-momento="amanecer"]{--colina1:#ecd3d3;--colina2:#f5e3de;--colina3:#fdf4ee;--montana:#cdb0bb;--nv-sombra:#dcbfc0}
.cabecera.con-dibujo[data-navidad][data-momento="atardecer"]{--colina1:#dbb0a2;--colina2:#ebc9b5;--colina3:#f8e2d0;--montana:#b98d8b;
  --nv:#fff3e6;--nv-sombra:#c99c8c;--arbol:#5a6247;--ventana:#ffcf6b}
.cabecera.con-dibujo[data-navidad][data-momento="noche"]{--cielo-1:#0d1836;--cielo-2:#26355a;--colina1:#34456b;--colina2:#4b6089;--colina3:#7088b0;
  --montana:#253456;--nv:#d5e1f2;--nv-sombra:#4c618c;--nv-abeto:#1d4a35;--nv-camello:#6f5342;--arbol:#223a3a;--camino:#8d94a8;
  --pared:#6d6474;--pared2:#5d5566}
.cabecera.con-dibujo[data-navidad]{--humo:#8c9cae}
.cabecera.con-dibujo[data-navidad][data-momento="noche"]{--humo:#b9c5da}
.cabecera.con-dibujo[data-navidad][data-momento="atardecer"]{--humo:#8f7472}
.cabecera.con-dibujo[data-navidad][data-momento="amanecer"]{--humo:#a08c9a}
.nv-nieve{fill:var(--nv)}.nv-borde{stroke:var(--nv);stroke-width:3;stroke-linejoin:round}
.nv-bola{fill:var(--nv);stroke:var(--nv-sombra);stroke-width:1.2}.nv-sombra{fill:var(--nv-sombra);opacity:.6}
.nv-brillo{fill:none;stroke:var(--nv);stroke-width:4;opacity:.7}
.nv-abeto{fill:var(--nv-abeto)}.nv-camello{fill:var(--nv-camello)}.nv-regalos path{stroke-width:2;fill:none}
.nv-cable{fill:none;stroke:#4a3b33;stroke-width:1}.nv-estrella{fill:#ffd25e}
.nv-luz.l0{fill:#e8453a}.nv-luz.l1{fill:#ffc53d}.nv-luz.l2{fill:#3fae6a}.nv-luz.l3{fill:#4a9be0}
.nv-luz .halo{opacity:0}
[data-momento="noche"] .nv-luz .halo,[data-momento="atardecer"] .nv-luz .halo{opacity:.34}
[data-momento="noche"] .nv-luz.l0{fill:#ff6a5c}[data-momento="noche"] .nv-luz.l2{fill:#6ee39a}[data-momento="noche"] .nv-luz.l3{fill:#7cc0ff}
[data-momento="noche"] .nv-estrella{filter:drop-shadow(0 0 5px #ffd25e)}
.con-dibujo[data-navidad]:not([data-momento="noche"]):not([data-momento="atardecer"]) .nv-belen{display:none}
.nv-rey{transition:transform 1.2s ease}
.con-dibujo[data-navidad] .nv-cae{display:block;position:absolute;inset:0;overflow:hidden;z-index:1;pointer-events:none}
.nv-cae i{position:absolute;left:0;right:0;bottom:0}
.nv-cae i:first-child{top:-260px;opacity:.95;background-image:""" + _copos(310, 260, (
    (22, 30, 2.6), (120, 96, 3), (208, 38, 2.2), (268, 170, 2.8), (66, 200, 2.4), (170, 226, 2))) + r"""}
.nv-cae i:last-child{top:-190px;opacity:.7;background-image:""" + _copos(230, 190, (
    (18, 120, 1.5), (84, 24, 1.7), (140, 88, 1.3), (196, 150, 1.6), (112, 168, 1.4))) + r"""}
.con-dibujo .felicitacion{display:inline-block;margin:12px 0 0;font:600 clamp(20px,2.4vw,27px)/1.2 var(--f-titulo,var(--f-texto));color:#a3231f}
.con-dibujo[data-momento="noche"] .felicitacion{color:#ffd98a}
.con-dibujo[data-momento="atardecer"] .felicitacion{color:#7d1512}
@media (prefers-reduced-motion:no-preference){
  .nv-cae i:first-child{animation:nv-cae1 11s linear infinite}.nv-cae i:last-child{animation:nv-cae2 15s linear infinite}
  @keyframes nv-cae1{to{transform:translateY(260px)}}
  @keyframes nv-cae2{to{transform:translateY(190px)}}
  .nv-luz{animation:nv-luz 3.2s ease-in-out infinite}
  .nv-luz.l1{animation-delay:-.8s}.nv-luz.l2{animation-delay:-1.6s}.nv-luz.l3{animation-delay:-2.4s}
  @keyframes nv-luz{0%,55%,100%{opacity:1}78%{opacity:.35}}
}
"""

JS = r"""(function(){
var c=document.querySelector('.cabecera.con-dibujo');if(!c)return;
var q=(location.search.match(/[?&]navidad=(\d+)/)||[])[1],d=new Date(),k=(d.getMonth()+1)*100+d.getDate();
if(q==='0')return;
if(q&&q.length>2)k=+q;else if(q==='1'&&k<1208&&k>106)k=1224;
if(k<1208&&k>106)return;
c.setAttribute('data-navidad','');
if(!c.hasAttribute('data-momento')){var t=document.documentElement.getAttribute('data-tema');
  c.setAttribute('data-momento',t==='oscuro'||(!t&&matchMedia('(prefers-color-scheme:dark)').matches)?'noche':'dia');}
/* la felicitación cambia: Navidad, Año Nuevo y Reyes */
var anio=d.getFullYear()+(d.getMonth()>5?1:0);
var p=document.createElement('p');p.className='felicitacion';
p.textContent=k>=1230||k<=104?'¡Feliz '+anio+'!':k<=106?'¡Felices Reyes!':'¡Feliz Navidad!';
var cif=c.querySelector('.cifras');if(cif)cif.parentNode.insertBefore(p,cif);
/* los Reyes Magos avanzan un poco cada día: salen en Navidad y llegan al pueblo el 6 de enero */
var dia=k>=1225?k-1225:k<=106?k-101+7:0,x=150+dia/12*395;
function suelo(x){var a=x<640?[0,260,240,225,420,262,640,238]:[640,238,860,214,1040,262,1240,236],i=0,f=1,m,n,s=0;
  for(;s<22;s++){m=(i+f)/2;n=1-m;
    if(n*n*n*a[0]+3*n*n*m*a[2]+3*n*m*m*a[4]+m*m*m*a[6]<x)i=m;else f=m;}
  return n*n*n*a[1]+3*n*n*m*a[3]+3*n*m*m*a[5]+m*m*m*a[7];}
[].forEach.call(c.querySelectorAll('.nv-rey'),function(r,i){var px=x-i*52;
  r.setAttribute('transform','translate('+px.toFixed(1)+' '+(suelo(px+19)+4).toFixed(1)+')');});
})();
"""
