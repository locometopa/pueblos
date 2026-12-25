"""Genera la web estática (carpeta 'sitio') a partir de los pueblos guardados."""
import html
import json
import shutil
import time
from pathlib import Path

from . import diseno as D
from . import extras as X
from . import maquetas as MQ
from . import mapa
from . import navidad as NV
from .datos import Almacen, normalizar, slugify

MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto",
         "septiembre", "octubre", "noviembre", "diciembre"]


def e(texto) -> str:
    return html.escape(str(texto or ""), quote=True)


def fecha_larga(iso: str) -> str:
    """'2024-05-12' -> '12 de mayo de 2024'; admite '2024-05' y '2024'."""
    partes = (iso or "").split("-")
    try:
        if len(partes) == 3:
            return f"{int(partes[2])} de {MESES[int(partes[1]) - 1]} de {partes[0]}"
        if len(partes) == 2:
            return f"{MESES[int(partes[1]) - 1]} de {partes[0]}"
    except (ValueError, IndexError):
        pass
    return iso or ""


def con_articulo(iso: str) -> str:
    """Para frases: 'el 12 de mayo de 2024', 'en mayo de 2024', 'en 2024'."""
    return ("el " if len((iso or "").split("-")) == 3 else "en ") + fecha_larga(iso)


def fecha_corta(iso: str) -> str:
    partes = (iso or "").split("-")
    try:
        if len(partes) >= 2:
            return f"{MESES[int(partes[1]) - 1].capitalize()} {partes[0]}"
    except (ValueError, IndexError):
        return ""
    return partes[0] if partes and partes[0].isdigit() else ""


def parrafos(texto: str) -> str:
    bloques = [b.strip() for b in (texto or "").replace("\r", "").split("\n\n") if b.strip()]
    return "\n".join(f"<p>{e(b).replace(chr(10), '<br>')}</p>" for b in bloques)


def numero(n) -> str:
    try:
        return f"{int(n):,}".replace(",", ".")
    except (TypeError, ValueError):
        return str(n)


def _orden_comunidad(c: str):
    return (c in ("", "Sin clasificar", "Fuera de España"), normalizar(c))


# ---------------------------------------------------------------------------- CSS
CSS = r"""
:root{
  --papel:#f5efe3; --papel-2:#ece3d2; --tinta:#2a2621; --tinta-2:#6b6257;
  --acento:#a8472a; --acento-2:#7c6a3b; --linea:#d8ccb6; --tarjeta:#fffaf0;
  --sombra:0 1px 2px rgba(60,40,20,.08),0 6px 18px rgba(60,40,20,.08);
  --radio:10px; --ancho:1180px;
  --f-titulo:"Fraunces",Georgia,"Times New Roman",serif;
  --f-texto:"Source Sans 3","Segoe UI",system-ui,sans-serif;
}
@media (prefers-color-scheme:dark){
  :root{--papel:#1c1a17;--papel-2:#26231f;--tinta:#efe7d8;--tinta-2:#b3a893;
    --acento:#e0835f;--acento-2:#c9b27a;--linea:#3a352e;--tarjeta:#24211d;
    --sombra:0 1px 2px rgba(0,0,0,.4),0 6px 18px rgba(0,0,0,.35)}
}
*{box-sizing:border-box}
html{-webkit-text-size-adjust:100%}
body{margin:0;color:var(--tinta);font:17px/1.6 var(--f-texto);background-color:var(--papel);
  background-image:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='64' height='64' viewBox='0 0 64 64'%3E%3Cg fill='none' stroke='%23a8472a' stroke-opacity='.09' stroke-width='1.3'%3E%3Cpath d='M32 8 L56 32 L32 56 L8 32Z'/%3E%3Ccircle cx='32' cy='32' r='7'/%3E%3Cpath d='M0 14 Q14 14 14 0 M50 0 Q50 14 64 14 M0 50 Q14 50 14 64 M64 50 Q50 50 50 64'/%3E%3C/g%3E%3Cg fill='%23a8472a' fill-opacity='.06'%3E%3Ccircle cx='32' cy='32' r='3'/%3E%3Ccircle cx='0' cy='0' r='5'/%3E%3Ccircle cx='64' cy='0' r='5'/%3E%3Ccircle cx='0' cy='64' r='5'/%3E%3Ccircle cx='64' cy='64' r='5'/%3E%3C/g%3E%3C/svg%3E")}
@media (prefers-color-scheme:dark){
  body{background-image:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='64' height='64' viewBox='0 0 64 64'%3E%3Cg fill='none' stroke='%23e0835f' stroke-opacity='.07' stroke-width='1.3'%3E%3Cpath d='M32 8 L56 32 L32 56 L8 32Z'/%3E%3Ccircle cx='32' cy='32' r='7'/%3E%3Cpath d='M0 14 Q14 14 14 0 M50 0 Q50 14 64 14 M0 50 Q14 50 14 64 M64 50 Q50 50 50 64'/%3E%3C/g%3E%3C/svg%3E")}
}
/* bandas de color a todo lo ancho */
.banda{position:relative;background:var(--banda);box-shadow:0 0 0 100vmax var(--banda);clip-path:inset(0 -100vmax)}
:root{--banda:#efe4cf}
@media (prefers-color-scheme:dark){:root{--banda:#24211d}}
img{max-width:100%;display:block}
a{color:var(--acento)}
.envoltorio{max-width:var(--ancho);margin:0 auto;padding:0 20px}

/* ---- cabecera portada ---- */
.cabecera{padding:64px 0 36px;border-bottom:1px solid var(--linea)}
.cabecera .sello{font:600 12px/1 var(--f-texto);letter-spacing:.18em;text-transform:uppercase;color:var(--acento)}
.cabecera h1{font:600 clamp(40px,7vw,76px)/1 var(--f-titulo);margin:14px 0 12px;letter-spacing:-.02em}
.cabecera p{margin:0;color:var(--tinta-2);font-size:19px;max-width:42ch}
.cifras{display:flex;gap:28px;flex-wrap:wrap;margin-top:28px}
.cifras div{font:600 30px/1 var(--f-titulo)}
.cifras span{display:block;font:500 13px/1.4 var(--f-texto);color:var(--tinta-2);text-transform:uppercase;letter-spacing:.08em;margin-top:6px}

/* ---- cabecera con el mapa de España de protagonista ---- */
.cabecera.con-mapa{padding:46px 0 0;border-bottom:0}
.cabecera.con-mapa .cifras{margin-top:18px;margin-bottom:4px}
.cabecera.con-mapa .mapa-sec{padding-top:18px}
.cabecera.con-mapa .mapa-cab h2{font-size:clamp(20px,2.4vw,26px)}
@media (max-width:760px){.cabecera.con-mapa{padding-top:30px}}

/* ---- cabecera con dibujo (de día; de noche en modo oscuro) ---- */
.cabecera.con-dibujo{position:relative;overflow:hidden;padding-bottom:0;border-bottom:0;
  background:linear-gradient(180deg,var(--cielo-1),var(--cielo-2) 55%,var(--papel))}
.con-dibujo .envoltorio{position:relative;z-index:2}
.cabecera.con-dibujo{padding-top:22px}
.con-dibujo h1{font-size:clamp(34px,5.4vw,58px);margin:8px 0 6px}
.con-dibujo p{font-size:17px}
.con-dibujo .cifras{margin-top:12px;gap:24px}
.con-dibujo .cifras div{font-size:24px}
.con-dibujo .cifras span{font-size:11.5px;margin-top:4px}
.paisaje{position:relative;margin-top:-66px;pointer-events:none}
.paisaje svg{display:block;width:100%;height:auto;overflow:visible}
@media (max-width:700px){
  .cabecera.con-dibujo{padding-top:22px}
  .con-dibujo .cifras{display:grid;grid-template-columns:repeat(4,auto);justify-content:start;gap:14px}
  .con-dibujo .cifras div{font-size:20px}
  .con-dibujo .cifras span{font-size:10px;letter-spacing:.05em}
  .paisaje{margin-top:32px}
  .paisaje svg{width:185%;margin-left:-43%}
}
:root{--cielo-1:#bfe0ea;--cielo-2:#e7f1ec;--astro:#ffd25e;--nube:#fffaf0;--colina1:#a9c58a;--colina2:#7fa455;--colina3:#5a803a;
  --montana:#a7b6c6;--tronco:#6b5236;
  --pared:#f3ebdc;--pared2:#e8ddc8;--tejado:#a8472a;--tejado2:#b8532f;--tejado3:#8d5a43;--ventana:#6b4630;--arbol:#3f6b2b;--camino:#cdb88f}
.paisaje .astro{fill:var(--astro)}.paisaje .nubes{fill:var(--nube);opacity:.75}.paisaje .estrellas{fill:#fff;opacity:0}
.paisaje .colina1{fill:var(--colina1)}.paisaje .colina2{fill:var(--colina2)}.paisaje .colina3{fill:var(--colina3)}
.paisaje .montana{fill:var(--montana)}.paisaje .tronco{fill:var(--tronco)}
.paisaje .pared{fill:var(--pared)}.paisaje .pared2{fill:var(--pared2)}.paisaje .tejado{fill:var(--tejado)}
.paisaje .tejado2{fill:var(--tejado2)}.paisaje .tejado3{fill:var(--tejado3)}.paisaje .ventana,.paisaje .campana,.paisaje .puerta{fill:var(--ventana)}
.paisaje .arbol{fill:var(--arbol)}.paisaje .camino{stroke:var(--camino);stroke-width:10;fill:none;stroke-linecap:round;opacity:.8}
.paisaje .suelo{fill:var(--papel)}
.paisaje .chimenea{fill:var(--tejado3)}
.paisaje .humo circle{fill:var(--humo,#fbf8f1);opacity:0;filter:blur(.8px);transform-box:fill-box;transform-origin:center;
  animation:humito 7.5s linear infinite}
.paisaje .humo circle:nth-child(2){animation-delay:-1.25s}
.paisaje .humo circle:nth-child(3){animation-delay:-2.50s}
.paisaje .humo circle:nth-child(4){animation-delay:-3.75s}
.paisaje .humo circle:nth-child(5){animation-delay:-5.00s}
.paisaje .humo circle:nth-child(6){animation-delay:-6.25s}
@keyframes humito{
  0%{opacity:0;transform:translate(0,2px) scale(.45)}
  8%{opacity:.9}
  35%{opacity:.8;transform:translate(5px,-20px) scale(1.05)}
  65%{opacity:.5;transform:translate(2px,-42px) scale(1.65)}
  100%{opacity:0;transform:translate(15px,-70px) scale(2.5)}
}
@media (prefers-reduced-motion:reduce){.paisaje .humo circle{animation:none;opacity:.7;transform:translate(3px,-10px) scale(.9)}
  .paisaje .humo circle:nth-child(2){opacity:.5;transform:translate(6px,-25px) scale(1.4)}.paisaje .humo circle:nth-child(n+3){opacity:0}}
.cabecera.con-dibujo[data-momento="noche"]{--humo:#aab6cc}.cabecera.con-dibujo[data-momento="atardecer"]{--humo:#fff1e2}
@media (prefers-color-scheme:dark){
  :root{--cielo-1:#0f1830;--cielo-2:#1d2236;--astro:#f1e6c8;--nube:#3a3f55;--colina1:#273029;--colina2:#1f2823;--colina3:#17201a;
    --montana:#222a3a;--tronco:#2e2820;
    --pared:#585060;--pared2:#4b4452;--tejado:#6b3a35;--tejado2:#73403a;--tejado3:#5a4438;--ventana:#ffcf6b;--arbol:#16231a;--camino:#3b3a44}
  .paisaje .estrellas{opacity:.85}.paisaje .nubes{opacity:.35}
  .paisaje .campana,.paisaje .puerta{fill:#2a2230}
  .cabecera.con-dibujo .sello{color:#f0a37f}
}
/* el cielo según la hora de quien visita la web (data-momento lo pone el script) */
.cabecera.con-dibujo[data-momento]{--colina1:#a9c58a;--colina2:#7fa455;--colina3:#5a803a;--montana:#a7b6c6;--tronco:#6b5236;
  --pared:#f3ebdc;--pared2:#e8ddc8;--tejado:#a8472a;--tejado2:#b8532f;--tejado3:#8d5a43;--ventana:#6b4630;--arbol:#3f6b2b;--camino:#cdb88f;
  --tinta:#2a2621;--tinta-2:#5e554a;color:var(--tinta)}
@media (prefers-color-scheme:dark){
  .cabecera.con-dibujo[data-momento]:not([data-momento="noche"]) .sello{color:color-mix(in srgb,var(--acento) 55%,#000)}
}
.cabecera.con-dibujo[data-momento] .paisaje .astro{transition:transform 1.5s ease,fill 1.5s ease}
.cabecera.con-dibujo[data-momento="dia"]{--cielo-1:#a9d2ee;--cielo-2:#e4eff1;--astro:#ffd25e;--nube:#ffffff}
.cabecera.con-dibujo[data-momento="dia"] .paisaje .astro{transform:translate(110px,-78px)}
.cabecera.con-dibujo[data-momento="dia"] .paisaje .nubes{opacity:.95}
.cabecera.con-dibujo[data-momento="amanecer"]{--cielo-1:#f2b5a7;--cielo-2:#fbe3c8;--astro:#ffb161;--nube:#ffe6dc}
.cabecera.con-dibujo[data-momento="amanecer"] .paisaje .astro{transform:translateY(16px)}
.cabecera.con-dibujo[data-momento="atardecer"]{--cielo-1:#e98a5f;--cielo-2:#f8c58f;--astro:#ef6a3a;--nube:#ffd2b0;
  --colina1:#93a068;--colina2:#6f8545;--colina3:#4e6531;--montana:#c3a08f;--pared:#efd5b8;--pared2:#e2c2a0;--ventana:#ffcf6b}
.cabecera.con-dibujo[data-momento="atardecer"] .paisaje .astro{transform:translateY(22px)}
.cabecera.con-dibujo[data-momento="amanecer"] .paisaje .nubes,.cabecera.con-dibujo[data-momento="atardecer"] .paisaje .nubes{opacity:.8}
.cabecera.con-dibujo[data-momento="noche"]{--cielo-1:#0f1830;--cielo-2:#1d2236;--astro:#f1e6c8;--nube:#3a3f55;--colina1:#273029;
  --colina2:#1f2823;--colina3:#17201a;--montana:#1e2636;--tronco:#2e2820;--pared:#585060;--pared2:#4b4452;--tejado:#6b3a35;--tejado2:#73403a;--tejado3:#5a4438;
  --ventana:#ffcf6b;--arbol:#16231a;--camino:#3b3a44;--tinta:#f1eadc;--tinta-2:#c3b9a9}
.cabecera.con-dibujo[data-momento="noche"] .paisaje .astro{transform-box:fill-box;transform-origin:center;
  transform:translate(-385px,-52px) scale(.55);filter:drop-shadow(0 0 7px rgba(255,246,222,.55))}
.cabecera.con-dibujo[data-momento="noche"] .paisaje .estrellas{opacity:.85}.cabecera.con-dibujo[data-momento="noche"] .paisaje .nubes{opacity:.35}
.cabecera.con-dibujo[data-momento="noche"] .paisaje .campana,.cabecera.con-dibujo[data-momento="noche"] .paisaje .puerta{fill:#2a2230}
.cabecera.con-dibujo[data-momento="noche"] .sello{color:#f0a37f}
.cabecera.con-dibujo[data-momento]:not([data-momento="noche"]) .paisaje .estrellas{opacity:0}
.cabecera.con-dibujo[data-momento]:not([data-momento="noche"]) .paisaje .campana,.cabecera.con-dibujo[data-momento]:not([data-momento="noche"]) .paisaje .puerta{fill:var(--ventana)}
.cabecera.con-dibujo[data-momento="atardecer"] .paisaje .campana,.cabecera.con-dibujo[data-momento="atardecer"] .paisaje .puerta{fill:#6b4630}
/* botón claro / oscuro */
.boton-tema{position:fixed;top:12px;right:12px;z-index:40;width:40px;height:40px;border-radius:50%;
  border:1px solid var(--linea);background:var(--tarjeta);color:var(--tinta);font-size:19px;line-height:1;cursor:pointer;
  box-shadow:var(--sombra);display:flex;align-items:center;justify-content:center;opacity:.92;transition:transform .2s}
.boton-tema:hover{transform:scale(1.08);opacity:1}
.boton-tema:focus-visible{outline:2px solid var(--acento);outline-offset:2px}
@media print{.boton-tema{display:none}}
@media (prefers-reduced-motion:no-preference){
  .paisaje .nubes{animation:nubes 42s linear infinite alternate}
  @keyframes nubes{to{transform:translateX(110px)}}
  .cabecera.con-dibujo[data-momento="noche"] .paisaje .estrellas circle{animation:titila 4.6s ease-in-out infinite}
  .cabecera.con-dibujo[data-momento="noche"] .paisaje .estrellas circle:nth-child(3n){animation-duration:6s;animation-delay:1.4s}
  .cabecera.con-dibujo[data-momento="noche"] .paisaje .estrellas circle:nth-child(3n+2){animation-duration:5.2s;animation-delay:2.6s}
  @keyframes titila{0%,100%{opacity:.9}50%{opacity:.18}}
}

/* ---- cabecera: foto grande ---- */
.cabecera.con-foto{position:relative;min-height:clamp(320px,48vh,520px);display:flex;align-items:flex-end;color:#fff;
  border-bottom:0;padding:0;overflow:hidden;background:#3a332b}
.con-foto>img{position:absolute;inset:0;width:100%;height:100%;object-fit:cover}
.con-foto::after{content:"";position:absolute;inset:0;background:linear-gradient(180deg,rgba(0,0,0,.35),rgba(0,0,0,0) 35%,rgba(0,0,0,.72))}
.con-foto .envoltorio{position:relative;z-index:2;width:100%;padding-top:40px;padding-bottom:34px}
.con-foto .sello{color:#ffd9c2}.con-foto p,.con-foto .cifras span{color:rgba(255,255,255,.85)}
.con-foto h1{font-size:clamp(36px,6vw,64px)}
.con-foto .pie-foto{position:absolute;right:14px;bottom:10px;z-index:2;font-size:13px;color:rgba(255,255,255,.85)}
.con-foto .pie-foto a{color:#fff}
/* ---- cabecera: collage ---- */
.cabecera.con-collage{position:relative;overflow:hidden;padding:44px 0 40px}
.con-collage .envoltorio{position:relative;display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1.1fr);gap:20px;align-items:center}
.collage{position:relative;height:300px}
.collage figure{position:absolute;margin:0;background:#fff;padding:7px 7px 24px;box-shadow:0 8px 24px rgba(40,25,10,.2);width:46%}
.collage figure img{width:100%;aspect-ratio:4/3;object-fit:cover}
.collage figcaption{font:500 13px var(--f-texto);color:#555;text-align:center;margin-top:4px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.collage figure:nth-child(1){left:2%;top:4%;transform:rotate(-6deg)}
.collage figure:nth-child(2){left:48%;top:0;transform:rotate(5deg)}
.collage figure:nth-child(3){left:20%;top:44%;transform:rotate(3deg)}
.collage figure:nth-child(4){left:58%;top:48%;transform:rotate(-4deg)}
.collage figure:nth-child(5){left:6%;top:60%;transform:rotate(-9deg);width:34%}
@media (max-width:760px){.con-collage .envoltorio{grid-template-columns:1fr}.collage{height:200px}.collage figure{width:40%}}
.cabecera.sencilla{padding:40px 0 30px}
/* ---- logo ---- */
.marca{display:flex;align-items:center;gap:12px}
.marca img{width:44px;height:44px;border-radius:12px;object-fit:cover;box-shadow:var(--sombra)}

/* ---- filtros ---- */
.filtros{position:sticky;top:0;z-index:5;background:color-mix(in srgb,var(--papel) 92%,transparent);
  backdrop-filter:blur(8px);border-bottom:1px solid var(--linea)}
.filtros .envoltorio{display:flex;gap:12px;align-items:center;padding-top:12px;padding-bottom:12px;flex-wrap:wrap}
.filtros input{flex:1 1 220px;min-width:0;font:inherit;padding:9px 14px;border:1px solid var(--linea);
  border-radius:999px;background:var(--tarjeta);color:var(--tinta)}
.chips{display:flex;gap:6px;overflow-x:auto;scrollbar-width:none;flex:1 1 100%}
.chips::-webkit-scrollbar{display:none}
.chips button{font:500 14px var(--f-texto);white-space:nowrap;padding:6px 12px;border-radius:999px;
  border:1px solid var(--linea);background:transparent;color:var(--tinta);cursor:pointer}
.chips button[aria-pressed=true]{background:var(--tinta);color:var(--papel);border-color:var(--tinta)}

/* ---- grupos y fichas ---- */
.comunidad{padding:44px 0 8px;scroll-margin-top:110px}
.comunidad>h2{font:600 34px/1.1 var(--f-titulo);margin:0 0 4px;display:flex;align-items:baseline;gap:12px}
.comunidad>h2 small{font:500 15px var(--f-texto);color:var(--tinta-2)}
.provincia h3{font:600 13px/1 var(--f-texto);letter-spacing:.14em;text-transform:uppercase;color:var(--acento-2);
  margin:22px 0 14px;display:flex;align-items:center;gap:10px}
.provincia h3::after{content:"";flex:1;height:1px;background:var(--linea)}
.rejilla{display:grid;grid-template-columns:repeat(auto-fit,minmax(228px,1fr));gap:18px}
.todas .rejilla,.pendientes .rejilla{grid-template-columns:repeat(auto-fill,minmax(250px,1fr))}
.todas>h2{margin-bottom:18px}
.ficha{position:relative;display:block;text-decoration:none;color:#fff;border-radius:14px;overflow:hidden;
  aspect-ratio:4/5;background:var(--papel-2);box-shadow:var(--sombra);
  transition:transform .22s,box-shadow .22s}
.ficha:hover{transform:translateY(-4px);box-shadow:0 2px 6px rgba(60,40,20,.14),0 16px 34px rgba(60,40,20,.22)}
.ficha img{position:absolute;inset:0;width:100%;height:100%;object-fit:cover;transition:transform .6s}
.ficha:hover img{transform:scale(1.06)}
.ficha::after{content:"";position:absolute;inset:0;pointer-events:none;
  background:linear-gradient(177deg,rgba(18,12,6,.12) 0%,rgba(18,12,6,0) 32%,rgba(18,12,6,.74) 100%)}
.ficha .cinta{position:absolute;top:12px;left:12px;z-index:2;font:600 11px/1 var(--f-texto);
  letter-spacing:.08em;text-transform:uppercase;color:#fff;background:rgba(18,12,6,.40);
  -webkit-backdrop-filter:blur(4px);backdrop-filter:blur(4px);padding:6px 11px;border-radius:999px}
.ficha .pie{position:absolute;left:0;right:0;bottom:0;z-index:2;padding:16px 16px 15px}
.ficha h4{font:600 23px/1.08 var(--f-titulo);margin:0;color:#fff;text-shadow:0 1px 12px rgba(0,0,0,.45)}
.ficha .pie p{margin:6px 0 0;font-size:13.5px;color:rgba(255,255,255,.9);display:flex;align-items:center;gap:7px}
.ficha .pie p::before{content:"";width:6px;height:6px;border-radius:50%;background:var(--acento);flex:none;
  box-shadow:0 0 0 3px rgba(255,255,255,.18)}
.ficha.pend::after{background:linear-gradient(177deg,rgba(18,12,6,.10),rgba(18,12,6,.55))}
.ficha.pend .cinta{background:color-mix(in srgb,var(--acento) 86%,#000)}
.ficha.pend img{filter:grayscale(.45)}
.ficha.nofoto{color:var(--tinta);background:
  repeating-linear-gradient(135deg,var(--tarjeta),var(--tarjeta) 12px,var(--papel-2) 12px,var(--papel-2) 13px)}
.ficha.nofoto::after{display:none}
.ficha.nofoto .inicial{position:absolute;top:10px;right:16px;z-index:1;font:600 76px/1 var(--f-titulo);color:var(--linea)}
.ficha.nofoto h4{color:var(--tinta);text-shadow:none}
.ficha.nofoto .pie p{color:var(--tinta-2)}
.ficha.nofoto .cinta{color:var(--acento-2);background:color-mix(in srgb,var(--acento-2) 15%,var(--tarjeta));backdrop-filter:none}
.sello-ico{width:1.1em;height:1.25em;flex:none;vertical-align:-.28em}
.ficha .sellos{position:absolute;top:10px;right:10px;z-index:2;display:flex;gap:6px}
.ficha .sello-mini{width:30px;height:30px;display:grid;place-items:center;
  background:rgba(18,12,6,.42);-webkit-backdrop-filter:blur(4px);backdrop-filter:blur(4px);border-radius:50%}
.ficha .sello-mini .sello-ico{width:19px;height:21px;vertical-align:0}
.ficha.nofoto .sello-mini{background:color-mix(in srgb,#e0b23e 22%,var(--tarjeta))}
.ficha.nofoto .sello-mini.magico{background:color-mix(in srgb,#6c3fb3 24%,var(--tarjeta))}
.sello-bonito{display:inline-flex;align-items:center;gap:7px;margin:14px 8px 0 0;font:600 13px/1.1 var(--f-texto);
  color:#fff;background:rgba(0,0,0,.32);-webkit-backdrop-filter:blur(4px);backdrop-filter:blur(4px);padding:7px 13px 7px 9px;border-radius:999px}
.heroe.sin-foto .sello-bonito{color:var(--tinta);background:color-mix(in srgb,#e0b23e 20%,var(--tarjeta))}
.heroe.sin-foto .sello-bonito.magico{background:color-mix(in srgb,#6c3fb3 20%,var(--tarjeta))}
.vacio{padding:60px 0;text-align:center;color:var(--tinta-2)}

/* ---- página de pueblo ---- */
.heroe{position:relative;min-height:min(70vh,620px);display:flex;align-items:flex-end;color:#fff;background:#3a332b}
.heroe img{position:absolute;inset:0;width:100%;height:100%;object-fit:cover}
.heroe::after{content:"";position:absolute;inset:0;background:linear-gradient(180deg,rgba(0,0,0,.25),rgba(0,0,0,0) 30%,rgba(0,0,0,.65))}
.heroe .envoltorio{position:relative;z-index:1;width:100%;padding-bottom:40px}
.heroe.sin-foto{min-height:260px;background:var(--papel-2);color:var(--tinta)}
.heroe.sin-foto::after{display:none}
.volver{position:absolute;top:18px;left:20px;z-index:2;color:inherit;text-decoration:none;font-weight:600;
  background:rgba(0,0,0,.35);padding:6px 14px;border-radius:999px;font-size:15px}
.heroe.sin-foto .volver{background:var(--tarjeta)}
.heroe .lugar{font:600 13px/1 var(--f-texto);letter-spacing:.16em;text-transform:uppercase;opacity:.9}
.heroe h1{font:600 clamp(42px,8vw,88px)/1 var(--f-titulo);margin:12px 0 10px;letter-spacing:-.02em}
.heroe .visitas{font-size:17px;opacity:.92}
.cuerpo{display:grid;grid-template-columns:minmax(0,1fr) 320px;gap:48px;padding:44px 20px 20px}
@media (max-width:860px){.cuerpo{grid-template-columns:1fr;gap:28px}}
.cuerpo h2{font:600 26px/1.2 var(--f-titulo);margin:0 0 12px}
.cuerpo section+section{margin-top:36px}
.cuerpo p{margin:0 0 14px}
.notas{background:var(--tarjeta);border-left:4px solid var(--acento);padding:18px 22px;border-radius:0 var(--radio) var(--radio) 0;box-shadow:var(--sombra)}
.notas h2{font-size:21px}
.nota-ia{font-size:13px;color:var(--tinta-2)}
.wiki{color:var(--tinta-2)}
.wiki .fuente,.cuerpo .fuente{font-size:14px;color:var(--tinta-2)}
.wiki>details>summary{cursor:pointer;font:600 15px var(--f-texto);color:var(--acento);padding:4px 0;list-style:none}
.wiki>details>summary::-webkit-details-marker{display:none}
.wiki>details>summary::before{content:"›";display:inline-block;margin-right:7px;transition:transform .15s}
.wiki>details[open]>summary::before{transform:rotate(90deg)}
.wiki>details>p:first-of-type{margin-top:8px}
.lugares{display:grid;grid-template-columns:repeat(auto-fill,minmax(170px,1fr));gap:12px;margin-bottom:8px}
.lugares .lugar{display:flex;flex-direction:column;background:var(--tarjeta);border-radius:10px;overflow:hidden;box-shadow:var(--sombra);
  text-decoration:none;color:var(--tinta);transition:transform .2s}
.lugares .lugar:hover{transform:translateY(-2px)}
.lugares .lugar img{width:100%;aspect-ratio:4/3;object-fit:cover}
.lugares .lugar .credito{padding:4px 10px 0;font-size:11px}
.lugares .lugar b{padding:6px 10px 10px;font-size:15px;line-height:1.3}
.lugares .lugar.sin-img{align-self:start}
.lugares .lugar.sin-img b{padding:14px 12px;border-left:3px solid var(--acento)}
.saber-mas details{background:var(--tarjeta);border-radius:10px;margin-bottom:8px;box-shadow:var(--sombra);overflow:hidden}
.saber-mas summary{cursor:pointer;padding:12px 16px;font:600 18px var(--f-titulo);list-style:none;display:flex;gap:10px;align-items:center}
.saber-mas summary::-webkit-details-marker{display:none}
.saber-mas summary::after{content:"+";margin-left:auto;font:400 22px var(--f-texto);color:var(--tinta-2)}
.saber-mas details[open] summary::after{content:"–"}
.saber-mas details>p{padding:0 16px;margin:0 0 12px}
.saber-mas details>p:last-child{padding-bottom:6px}
.datos{background:var(--tarjeta);border-radius:var(--radio);padding:22px;box-shadow:var(--sombra);align-self:start;position:sticky;top:20px}
.datos .escudo{width:84px;margin:0 auto 14px}
.datos dl{margin:0;display:grid;grid-template-columns:auto 1fr;gap:8px 14px;font-size:15px}
.datos dt{color:var(--tinta-2)}
.datos dd{margin:0;text-align:right;font-weight:600}
.datos .enlaces{margin-top:16px;display:flex;flex-direction:column;gap:6px;font-size:15px}
.galeria{padding:10px 20px 40px}
.galeria h2{font:600 26px/1.2 var(--f-titulo);margin:0 0 16px}
.mosaico{columns:3 260px;column-gap:12px}
.mosaico figure{margin:0 0 12px;break-inside:avoid}
.mosaico a.ampliar{display:block;border-radius:8px;overflow:hidden;cursor:zoom-in}
.mosaico figcaption{font-size:14px;color:var(--tinta-2);padding:6px 2px 0}
.credito{font-size:12px;color:var(--tinta-2)}
.credito a{color:inherit}
.credito-heroe{position:absolute;right:12px;bottom:8px;z-index:1;font-size:11px;opacity:.85;max-width:60%;text-align:right}
.credito-heroe a{color:inherit}
/* móvil: el crédito va en una sola línea al pie de la foto, debajo del nombre (sin pisar el texto) */
@media (max-width:700px){
  .heroe .envoltorio{padding-bottom:52px}
  .credito-heroe{left:16px;right:16px;bottom:9px;max-width:none;text-align:left;font-size:10.5px;line-height:1.35;opacity:.8;
    display:-webkit-box;-webkit-box-orient:vertical;-webkit-line-clamp:2;line-clamp:2;overflow:hidden}
  .credito-heroe .c-origen{display:none}
  .m-album .credito-heroe{left:36px;right:36px;bottom:36px}
  .m-album .heroe .envoltorio{padding-bottom:80px}
  .m-moderna .credito-heroe{left:20px;right:20px;bottom:12px}
}
.vecinos{display:flex;justify-content:space-between;gap:16px;border-top:1px solid var(--linea);padding:22px 20px}
.vecinos a{text-decoration:none;font-weight:600;max-width:48%}
.vecinos small{display:block;color:var(--tinta-2);font-weight:500}

/* ---- visor ---- */
.visor{position:fixed;inset:0;z-index:50;background:rgba(10,8,6,.94);display:none;align-items:center;justify-content:center}
.visor.abierto{display:flex}
.visor img{max-width:94vw;max-height:86vh;object-fit:contain}
.visor p{position:absolute;bottom:14px;left:0;right:0;text-align:center;color:#ddd;margin:0;font-size:15px}
.visor button{position:absolute;background:none;border:0;color:#fff;font-size:42px;cursor:pointer;padding:16px;line-height:1}
.visor .cerrar{top:6px;right:10px;font-size:34px}
.visor .ant{left:4px}.visor .sig{right:4px}

@media (max-width:640px){
  .todas .rejilla,.pendientes .rejilla{grid-template-columns:1fr 1fr;gap:12px}
  .ficha .cinta{top:9px;left:9px;font-size:9.5px;letter-spacing:.04em;padding:5px 8px}
  .ficha .sellos{top:auto;right:8px;top:36px}
  .ficha .pie{padding:12px}.ficha h4{font-size:19px}.ficha .pie p{font-size:12.5px;margin-top:4px}
}

/* ---- mapa de rascar ---- */
:root{--rasca:#cfc6b4;--rasca-2:#bdb29c;--pendiente:#2f6f6a}
@media (prefers-color-scheme:dark){:root{--rasca:#3b3630;--rasca-2:#4a443c;--pendiente:#7fc4bb}}
.mapa-sec{padding-top:26px;padding-bottom:28px}
.comunidad:nth-of-type(odd){background:var(--banda);box-shadow:0 0 0 100vmax var(--banda);clip-path:inset(0 -100vmax);padding-bottom:30px}
.pendientes{background:color-mix(in srgb,var(--pendiente) 10%,var(--papel));box-shadow:0 0 0 100vmax color-mix(in srgb,var(--pendiente) 10%,var(--papel));clip-path:inset(0 -100vmax);padding-bottom:30px}
.mapa-cab{display:flex;justify-content:space-between;align-items:flex-end;gap:20px;flex-wrap:wrap;margin-bottom:14px}
.mapa-cab h2{font:600 34px/1.1 var(--f-titulo);margin:0}
.mapa-cab p{margin:4px 0 0;color:var(--tinta-2)}
.progreso{width:min(340px,100%)}
.progreso .barra{height:11px;border-radius:99px;background:color-mix(in srgb,var(--tinta) 14%,transparent);
  box-shadow:inset 0 0 0 1px color-mix(in srgb,var(--tinta) 22%,transparent);overflow:hidden}
.progreso .barra i{display:block;height:100%;min-width:16px;width:0;border-radius:99px;
  background:linear-gradient(90deg,color-mix(in srgb,var(--acento) 80%,#000),var(--acento));
  box-shadow:0 0 10px color-mix(in srgb,var(--acento) 50%,transparent);
  transition:width 1.6s cubic-bezier(.2,.8,.2,1)}
.progreso small{display:block;margin-top:7px;color:var(--tinta-2);font-size:14px;text-align:right}
.mapa-marco{position:relative;background:var(--tarjeta);border-radius:16px;box-shadow:var(--sombra);overflow:hidden}
.mapa-marco svg{display:block;width:100%;height:auto;max-height:min(86vh,820px);margin:0 auto;touch-action:manipulation;
  background:var(--mar)}
.vecino{fill:var(--vecino);stroke:var(--tarjeta);stroke-width:.6}
:root{--mar:#eef1ec;--vecino:#e4dccd}
@media (prefers-color-scheme:dark){:root{--mar:#1f2326;--vecino:#2c2924}}
.prov{fill:var(--rasca);stroke:var(--papel);stroke-width:.8;transition:fill .2s}
.prov.tapada{fill:url(#rascado)}
.prov.tapada:hover{fill:var(--rasca-2)}
.prov.destapada{fill:transparent;stroke:var(--tarjeta);stroke-width:1.2;cursor:pointer}
.prov.destapada:hover{fill:rgba(255,255,255,.18)}
.prov.solo-color{fill:var(--acento);opacity:.75}
.foto-prov{opacity:0;transition:opacity 1.2s ease}
.foto-prov.ver{opacity:1}
.velo{fill:var(--rasca);pointer-events:none;transition:opacity 1.2s ease}
.borde-canarias{fill:var(--mar);stroke:var(--linea);stroke-width:1}
.chincheta{cursor:pointer}
.chincheta .zona{fill:transparent;stroke:none}
.chincheta .punto{transition:transform .15s;transform-box:fill-box;transform-origin:center}
.chincheta:hover .punto,.chincheta.activa .punto{transform:scale(1.5)}
.chincheta.visitado .punto{fill:var(--acento);stroke:#fff;stroke-width:1.5}
.chincheta.pendiente .punto{fill:var(--tarjeta);stroke:var(--pendiente);stroke-width:2.2;stroke-dasharray:3 2}
.prov.elegida{stroke:var(--acento);stroke-width:2.4}
.mapa-marco.sin-pendientes .chincheta.pendiente{display:none}
.globo{position:absolute;pointer-events:none;background:var(--tinta);color:var(--papel);padding:7px 11px;border-radius:8px;
  font-size:14px;line-height:1.35;max-width:240px;opacity:0;transform:translate(-50%,calc(-100% - 12px));transition:opacity .12s;z-index:3}
.globo b{font-family:var(--f-titulo);font-size:16px}
.globo.ver{opacity:1}
.globo.abajo{transform:translate(-50%,16px)}
.mapa-pie{display:flex;gap:18px;flex-wrap:wrap;align-items:center;padding:12px 16px;border-top:1px solid var(--linea);font-size:14px;color:var(--tinta-2)}
.mapa-pie .muestra{display:inline-block;width:12px;height:12px;border-radius:50%;vertical-align:-1px;margin-right:6px}
.mapa-pie .m-vis{background:var(--acento);border:2px solid #fff}
.mapa-pie .m-pen{border:2px dashed var(--pendiente)}
.mapa-pie .m-tap{background:var(--rasca);border-radius:3px}
.mapa-pie label{margin-left:auto;cursor:pointer;display:flex;align-items:center;gap:6px}
.panel-prov{padding:14px 16px;border-top:1px solid var(--linea);display:none}
.panel-prov.ver{display:block}
.panel-prov h3{font:600 22px var(--f-titulo);margin:0 0 6px}
.panel-prov ul{list-style:none;margin:0;padding:0;display:flex;flex-wrap:wrap;gap:8px}
.panel-prov li a{display:inline-block;padding:5px 12px;border-radius:99px;background:var(--papel-2);text-decoration:none;color:var(--tinta);font-size:15px}
.panel-prov li.pend a{background:transparent;border:1.5px dashed var(--pendiente);color:var(--pendiente)}
.etiqueta-pend{display:inline-block;font:600 12px/1 var(--f-texto);letter-spacing:.12em;text-transform:uppercase;
  padding:6px 10px;border-radius:99px;border:1.5px dashed currentColor;margin-top:10px}
.pendientes{padding-top:44px}
.pendientes>h2{font:600 34px/1.1 var(--f-titulo);margin:0 0 4px}
.pendientes>p{color:var(--tinta-2);margin:0 0 18px}
footer{border-top:1px solid var(--linea);margin-top:40px;padding:26px 0 40px;color:var(--tinta-2);font-size:14px}
"""

# estilos de las rutas míticas (índice y ficha de ruta)
CSS_RUTAS_M = r"""
.ruta-ico{color:var(--acento)}
.ruta-cab{padding:40px 0 30px;border-bottom:1px solid var(--linea)}
.ruta-cab .volver{display:inline-block;margin-bottom:16px;color:var(--acento);text-decoration:none;font-size:15px}
.ruta-cab .volver:hover{text-decoration:underline}
.ruta-cab .sello{display:inline-flex;align-items:center;gap:7px;font:600 12px/1 var(--f-texto);letter-spacing:.16em;text-transform:uppercase;color:var(--acento)}
.ruta-cab .sello .sello-ico{width:17px;height:17px}
.ruta-cab h1{margin:12px 0 6px;font:600 clamp(30px,5vw,46px)/1.05 var(--f-titulo,var(--f-texto));text-wrap:balance}
.ruta-cab>.envoltorio>p{margin:0;color:var(--tinta-2);font-size:19px;max-width:48ch}
.ruta-cab .cifras{display:flex;gap:30px;flex-wrap:wrap;margin-top:22px;font:600 30px/1 var(--f-titulo,var(--f-texto))}
.ruta-cab .cifras span{display:block;font:500 13px/1.4 var(--f-texto);color:var(--tinta-2);text-transform:uppercase;letter-spacing:.08em;margin-top:6px}
/* índice de rutas */
.ruta-lista{padding:34px 0 10px;display:grid;gap:16px}
.ruta-tarjeta{display:flex;align-items:center;gap:18px;padding:20px 22px;border:1px solid var(--linea);border-radius:16px;
  background:var(--tarjeta);text-decoration:none;color:inherit;transition:transform .15s,box-shadow .15s,border-color .15s}
.ruta-tarjeta:hover{transform:translateY(-2px);box-shadow:0 12px 30px rgba(40,25,10,.12);border-color:color-mix(in srgb,var(--acento) 40%,var(--linea))}
.ruta-tarjeta .r-marca{flex:none;width:52px;height:52px;display:grid;place-items:center;border-radius:50%;
  background:color-mix(in srgb,var(--acento) 12%,var(--papel));color:var(--acento)}
.ruta-tarjeta .r-marca .sello-ico{width:28px;height:28px}
.ruta-tarjeta .r-cuerpo{flex:1;min-width:0}
.ruta-tarjeta h3{margin:0;font:600 22px/1.15 var(--f-titulo,var(--f-texto))}
.ruta-tarjeta .r-sub{margin:3px 0 0;color:var(--tinta-2);font-size:16px}
.ruta-tarjeta .r-meta{margin:8px 0 0;font-size:13.5px;color:var(--tinta-2);letter-spacing:.02em}
.ruta-tarjeta .r-tengo{display:inline-block;margin-top:9px;padding:3px 10px;border-radius:999px;font-size:12.5px;font-weight:600;
  background:color-mix(in srgb,var(--acento) 16%,var(--papel));color:var(--acento)}
.ruta-tarjeta .r-flecha{flex:none;font-size:22px;color:var(--tinta-2);transition:transform .15s}
.ruta-tarjeta:hover .r-flecha{transform:translateX(3px);color:var(--acento)}
/* ficha de una ruta */
.ruta-detalle{padding:34px 0 10px;display:grid;gap:40px;max-width:760px}
.r-historia p{margin:0 0 16px;font-size:18px}
.r-historia p:first-child::first-letter{font-size:3.1em;float:left;line-height:.78;margin:4px 10px 0 0;color:var(--acento);font-family:var(--f-titulo,var(--f-texto));font-weight:700}
.r-provincias h2,.r-itinerario h2{margin:0 0 16px;font:600 24px/1.1 var(--f-titulo,var(--f-texto))}
.r-provincias h2 small,.r-provincias h2 small{font-weight:500;color:var(--tinta-2);font-size:15px}
.r-chips{display:flex;flex-wrap:wrap;gap:8px}
.r-chip{padding:5px 13px;border:1px solid var(--linea);border-radius:999px;background:var(--tarjeta);font-size:14px;color:var(--tinta-2)}
.hitos{list-style:none;margin:0;padding:0}
.hitos>.hito{position:relative;display:flex;gap:18px;padding:0 0 26px}
.hitos>.hito::before{content:"";position:absolute;left:17px;top:6px;bottom:-6px;width:2px;background:var(--linea)}
.hitos>.hito:last-child::before{display:none}
.hitos>.hito .h-punto{flex:none;width:36px;height:36px;border-radius:50%;display:grid;place-items:center;z-index:1;
  background:var(--papel);border:2px solid var(--linea);font:600 14px/1 var(--f-texto);color:var(--tinta-2)}
.hitos>.hito.tengo .h-punto{background:var(--acento);border-color:var(--acento);color:#fff}
.hitos>.hito .h-cuerpo{padding-top:3px}
.hitos>.hito .h-cuerpo h3{margin:0;font:600 19px/1.2 var(--f-titulo,var(--f-texto))}
.hitos>.hito .h-cuerpo h3 small{font-weight:500;color:var(--tinta-2);font-size:14px;margin-left:6px}
.hitos>.hito .h-nota{margin:4px 0 0;color:var(--tinta-2);font-size:15.5px}
.hitos>.hito .h-tengo{display:inline-block;margin-top:7px;font-size:14px;font-weight:600;color:var(--acento);text-decoration:none}
.hitos>.hito .h-tengo:hover{text-decoration:underline}
/* acceso a las rutas desde la portada */
.rutas-acceso{margin:22px 0 4px}
.rutas-acceso a{display:flex;align-items:center;gap:14px;padding:15px 18px;border:1px solid var(--linea);border-radius:16px;
  background:var(--tarjeta);color:var(--tinta);text-decoration:none;box-shadow:var(--sombra);transition:border-color .15s,transform .15s,box-shadow .15s}
.rutas-acceso a:hover{border-color:color-mix(in srgb,var(--acento) 45%,var(--linea));transform:translateY(-1px);box-shadow:0 10px 26px rgba(40,25,10,.12)}
.rutas-acceso .ra-ico{flex:none;width:44px;height:44px;display:grid;place-items:center;border-radius:50%;
  background:color-mix(in srgb,var(--acento) 12%,var(--papel));color:var(--acento)}
.rutas-acceso .ra-ico .sello-ico{width:24px;height:24px}
.rutas-acceso .ra-txt{flex:1;min-width:0;display:flex;flex-direction:column;gap:2px}
.rutas-acceso .ra-txt b{font:600 18px/1.2 var(--f-titulo,var(--f-texto))}
.rutas-acceso .ra-txt small{color:var(--tinta-2);font-size:14px}
.rutas-acceso .ra-flecha{flex:none;font-size:20px;color:var(--tinta-2);transition:transform .15s}
.rutas-acceso a:hover .ra-flecha{transform:translateX(3px);color:var(--acento)}
@media (max-width:560px){.ruta-tarjeta{padding:16px}.ruta-tarjeta .r-flecha{display:none}}
"""

JS_INDICE = r"""
(function(){
  var q=document.getElementById('buscar'), chips=document.querySelectorAll('.chips button'), actual='';
  function filtrar(){
    var t=(q.value||'').toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g,'');
    document.querySelectorAll('.comunidad').forEach(function(sec){
      var vis=0;
      sec.querySelectorAll('.ficha').forEach(function(f){
        var ok=(!actual||(f.dataset.c||sec.dataset.comunidad)===actual)&&(!t||f.dataset.buscar.indexOf(t)>-1); f.hidden=!ok; if(ok)vis++;});
      sec.hidden=!vis; var c=sec.querySelector('.cuantos'); if(c)c.textContent=vis+(vis===1?' pueblo':' pueblos');});
    var nada=document.getElementById('nada'); if(nada) nada.hidden=!!document.querySelector('.ficha:not([hidden])');
  }
  q&&q.addEventListener('input',filtrar);
  chips.forEach(function(b){b.addEventListener('click',function(){
    actual=b.dataset.c; chips.forEach(function(x){x.setAttribute('aria-pressed',x===b)}); filtrar();});});
})();
"""

JS_MAPA = r"""
(function(){
  var datos=JSON.parse(document.getElementById('datos-mapa').textContent);
  var marco=document.querySelector('.mapa-marco'); if(!marco||!window.d3||!window.PROVINCIAS_ES) return;
  var W=960,H=620, svg=d3.select(marco).insert('svg',':first-child').attr('viewBox','0 0 '+W+' '+H)
      .attr('role','img').attr('aria-label','Mapa de las provincias visitadas');
  var globo=d3.select(marco).append('div').attr('class','globo');
  var defs=svg.append('defs');
  var pat=defs.append('pattern').attr('id','rascado').attr('patternUnits','userSpaceOnUse').attr('width',6).attr('height',6)
      .attr('patternTransform','rotate(45)');
  pat.append('rect').attr('width',6).attr('height',6).attr('style','fill:var(--rasca)');
  pat.append('line').attr('x1',0).attr('y1',0).attr('x2',0).attr('y2',6).attr('style','stroke:var(--rasca-2);stroke-width:1.2');
  var panel=document.querySelector('.panel-prov');

  // el globo con el nombre nunca se sale del mapa: si no cabe encima del punto va debajo, y se aparta de los bordes
  function verGlobo(ev,html){var r=marco.getBoundingClientRect(), x=ev.clientX-r.left, y=ev.clientY-r.top;
     globo.html(html).classed('ver',true).classed('abajo',false);
     var n=globo.node(), w=n.offsetWidth, h=n.offsetHeight, abajo=y-h-14<6;
     x=Math.max(w/2+6,Math.min(r.width-w/2-6,x));
     globo.classed('abajo',abajo).style('left',x+'px').style('top',y+'px');}
  function ocultar(){globo.classed('ver',false);}
  var tactil=window.matchMedia&&matchMedia('(hover:none)').matches, temporizador=null;
  function avisoTactil(ev,html){ if(!tactil) return; verGlobo(ev,html); clearTimeout(temporizador);
     temporizador=setTimeout(ocultar,2600); }
  window.addEventListener('scroll',function(){ if(tactil) ocultar(); },{passive:true});

  (function(geo){
    var proy=d3.geoConicConformalSpain().fitExtent([[10,10],[W-10,H-10]],geo), ruta=d3.geoPath(proy);
    // Canarias se acerca a la Península (al sur de Portugal) para que el mapa entero se vea más grande
    function esCan(id){return id==='35'||id==='38';}
    var bc=ruta.bounds({type:'FeatureCollection',features:geo.features.filter(function(f){return esCan(f.id);})});
    var esq=proy([-6.9,36.75]), mc=9, dx=esq?esq[0]-mc-bc[1][0]:0, dy=esq?esq[1]+mc-bc[0][1]:0;
    function mover(id){return esCan(id)?'translate('+dx+','+dy+')':null;}
    var capaVecinos=svg.append('g').attr('class','vecinos');
    if(window.VECINOS_ES) window.VECINOS_ES.features.forEach(function(f){ capaVecinos.append('path').attr('class','vecino').attr('d',ruta(f)); });
    var capaFotos=svg.append('g'), capaProv=svg.append('g'), capaVelo=svg.append('g'), capaPins=svg.append('g');
    svg.insert('rect','.vecinos + g').attr('class','borde-canarias').attr('x',bc[0][0]+dx-mc).attr('y',bc[0][1]+dy-mc).attr('rx',6)
      .attr('width',bc[1][0]-bc[0][0]+2*mc).attr('height',bc[1][1]-bc[0][1]+2*mc);
    var orden=0;
    geo.features.forEach(function(f){
      var info=datos.prov[f.id], d=ruta(f);
      if(info&&info.foto){
        var b=ruta.bounds(f), id='c'+f.id;
        defs.append('clipPath').attr('id',id).append('path').attr('d',d);
        var img=capaFotos.append('image').attr('class','foto-prov').attr('href',info.foto)
          .attr('x',b[0][0]).attr('y',b[0][1]).attr('width',b[1][0]-b[0][0]).attr('height',b[1][1]-b[0][1])
          .attr('preserveAspectRatio','xMidYMid slice').attr('clip-path','url(#'+id+')').attr('transform',mover(f.id));
        var velo=capaVelo.append('path').attr('class','velo').attr('d',d).attr('transform',mover(f.id));
        (function(img,velo,n){setTimeout(function(){img.classed('ver',true);velo.style('opacity',0);},400+n*160);})(img,velo,orden++);
      }
      capaProv.append('path').attr('d',d).attr('transform',mover(f.id))
        .attr('class','prov '+(info?(info.foto?'destapada':'destapada solo-color'):'tapada'))
        .on('mousemove',function(ev){ if(!tactil) verGlobo(ev,textoProv(f,info)); })
        .on('mouseleave',function(){ if(!tactil) ocultar(); })
        .on('click',function(ev){ capaProv.selectAll('.elegida').classed('elegida',false);
          d3.select(this).classed('elegida',true).raise(); avisoTactil(ev,textoProv(f,info)); mostrarPanel(f); });
    });
    datos.pueblos.forEach(function(p){
      if(p.lat==null) return; var xy=proy([p.lon,p.lat]); if(!xy) return; if(esCan(p.prov)) xy=[xy[0]+dx,xy[1]+dy];
      var pos=capaPins.append('g').attr('transform','translate('+xy[0]+','+xy[1]+')');
      var g=pos.append('g').attr('class','escala').append('g').attr('class','chincheta '+p.estado);
      g.append('circle').attr('class','zona').attr('r',11);
      g.append('circle').attr('class','punto').attr('r',p.estado=='pendiente'?5:4.5);
      var texto='<b>'+p.nombre+'</b><br>'+(p.estado=='pendiente'?'Por visitar':(p.fecha||'Visitado'));
      g.on('mousemove',function(ev){ if(!tactil) verGlobo(ev,texto); })
       .on('mouseleave',function(){ if(!tactil) ocultar(); })
       .on('click',function(ev){
         ev.stopPropagation();
         // en el móvil: primer toque enseña el nombre; el segundo abre el pueblo
         if(tactil && !g.classed('activa')){ capaPins.selectAll('.activa').classed('activa',false); g.classed('activa',true);
           avisoTactil(ev,texto+'<br><small>Toca otra vez para abrir</small>'); return; }
         location.href=p.url; });
    });
    // encuadre justo (sin mar de sobra), así el mapa se ve grande también en el móvil
    // con aire arriba (chinchetas y nombres de la costa norte) y a los lados; en el móvil, más (las chinchetas son mayores)
    var bb=null; try{ bb=capaProv.node().getBBox(); }catch(e){}
    function encuadrar(){ if(!bb||!bb.width) return; var w=svg.node().getBoundingClientRect().width||W;
      var k=Math.max(1,Math.min(2.6,(bb.width/w)*(tactil?1.15:0.9)));
      var m=Math.max(14,bb.width*.025,13*k), arriba=Math.max(46,bb.height*.09,30*k);
      svg.attr('viewBox',[bb.x-m,bb.y-arriba,bb.width+2*m,bb.height+arriba+m].join(' ')); }
    encuadrar(); window.addEventListener('resize',encuadrar);
    // chinchetas del mismo tamaño en pantalla, también cuando el mapa se ve pequeño (móvil)
    function tamPins(){ var vb=svg.node().viewBox.baseVal, w=svg.node().getBoundingClientRect().width; if(!w||!vb) return;
      var k=Math.max(1,Math.min(2.6,(vb.width/w)*(tactil?1.15:0.9)));
      capaPins.selectAll('.escala').attr('transform','scale('+k+')'); }
    tamPins(); window.addEventListener('resize',tamPins);
  })(window.PROVINCIAS_ES);

  function textoProv(f,info){
    var t='<b>'+f.properties.nombre+'</b>';
    if(info) t+='<br>'+info.n+(info.n==1?' pueblo visitado':' pueblos visitados'); else t+='<br>Sin destapar';
    if(datos.pend[f.id]) t+='<br>'+datos.pend[f.id]+' por visitar';
    return t;
  }
  function mostrarPanel(f){
    var lista=datos.pueblos.filter(function(p){return p.prov==f.id;});
    var html='<h3>'+f.properties.nombre+'</h3>';
    if(!lista.length) html+='<p style="margin:0;color:var(--tinta-2)">Todavía no has estado aquí.</p>';
    else html+='<ul>'+lista.map(function(p){return '<li class="'+(p.estado=='pendiente'?'pend':'')+'"><a href="'+p.url+'">'+p.nombre+
      (p.estado=='pendiente'?' · por visitar':'')+'</a></li>';}).join('')+'</ul>';
    panel.innerHTML=html; panel.classList.add('ver');
    var r=panel.getBoundingClientRect();
    if(r.bottom>innerHeight) panel.scrollIntoView({behavior:'smooth',block:'nearest'});
  }
  var cb=document.getElementById('ver-pendientes');
  if(cb) cb.addEventListener('change',function(){marco.classList.toggle('sin-pendientes',!cb.checked);});
  var barra=document.querySelector('.progreso .barra i');
  if(barra) setTimeout(function(){barra.style.width=barra.dataset.w;},300);
})();
"""

JS_CABECERA = r"""
(function(){var d=document.getElementById('fotos-cab');if(!d)return;var f=JSON.parse(d.textContent);if(f.length<2)return;
  var x=f[Math.floor(Math.random()*f.length)],img=document.getElementById('foto-cab'),a=document.getElementById('foto-cab-enlace');
  img.src=x.src;a.href=x.url;a.textContent=x.nombre;})();
"""

JS_VISOR = r"""
(function(){
  var enlaces=[].slice.call(document.querySelectorAll('.mosaico a.ampliar')); if(!enlaces.length) return;
  var v=document.querySelector('.visor'), img=v.querySelector('img'), pie=v.querySelector('p'), i=0;
  function ver(n){i=(n+enlaces.length)%enlaces.length; img.src=enlaces[i].href; pie.textContent=enlaces[i].dataset.pie||''; v.classList.add('abierto');}
  function cerrar(){v.classList.remove('abierto'); img.removeAttribute('src');}
  enlaces.forEach(function(a,n){a.addEventListener('click',function(ev){ev.preventDefault();ver(n);});});
  v.querySelector('.cerrar').onclick=cerrar; v.querySelector('.ant').onclick=function(){ver(i-1)}; v.querySelector('.sig').onclick=function(){ver(i+1)};
  v.addEventListener('click',function(ev){if(ev.target===v)cerrar();});
  document.addEventListener('keydown',function(ev){if(!v.classList.contains('abierto'))return;
    if(ev.key==='Escape')cerrar(); if(ev.key==='ArrowLeft')ver(i-1); if(ev.key==='ArrowRight')ver(i+1);});
})();
"""


_URL = ""          # dirección pública de la web (para WhatsApp)
_ICONOS = False    # icono-192/512.png generados
_CFG = {}
_IMG_PORTADA = False
_VERSION_RECURSOS = "1"   # cambia cuando cambian estilos o mapa: así el navegador no usa copias viejas
_DISENO = D.normalizar({})
_LOGO = False
_PREVIA = False


def _script_previa(raiz: str) -> str:
    """Solo en la vista previa del programa: la página se recarga sola cuando cambias el diseño."""
    return ("<script>(function(){var v=null;function mirar(){var s=document.createElement('script');"
            f"s.src='{raiz}_previa_v.js?t='+Date.now();s.onload=function(){{if(v===null)v=window.__PREVIA_V;"
            "else if(window.__PREVIA_V!==v){location.reload();}s.remove();};s.onerror=function(){s.remove();};"
            "document.head.appendChild(s);}setInterval(mirar,1200);mirar();})();</script>")


JS_TEMA = r"""(function(){
var b=document.querySelector('.boton-tema');if(!b)return;var h=document.documentElement;
var mq=window.matchMedia?matchMedia('(prefers-color-scheme: dark)'):null;
function actual(){var t=h.getAttribute('data-tema');return t||(mq&&mq.matches?'oscuro':'claro');}
function pintar(){var o=actual()==='oscuro';b.textContent=o?'☀':'☾';
  b.setAttribute('aria-label',o?'Cambiar a modo claro':'Cambiar a modo oscuro');
  var m=document.querySelector('meta[name=theme-color]');
  if(m){var c=getComputedStyle(h).getPropertyValue('--papel').trim();if(c)m.setAttribute('content',c);}}
b.addEventListener('click',function(){var n=actual()==='oscuro'?'claro':'oscuro';h.setAttribute('data-tema',n);
  try{localStorage.setItem('pueblos-tema',n)}catch(e){}pintar();});
if(mq&&mq.addEventListener)mq.addEventListener('change',pintar);pintar();})();
"""

JS_CIELO = r"""(function(){
var c=document.querySelector('.cabecera.con-dibujo');if(!c)return;
var RAD=Math.PI/180,LAT=40.4,LON=-3.7;
function sol(d){ /* salida y puesta del sol (horas UTC) en el centro de España */
  var ini=Date.UTC(d.getUTCFullYear(),0,0),n=Math.floor((d-ini)/864e5);
  var dec=23.44*Math.sin(2*Math.PI*(284+n)/365)*RAD,B=2*Math.PI*(n-81)/364;
  var E=9.87*Math.sin(2*B)-7.53*Math.cos(B)-1.5*Math.sin(B);
  var x=(Math.sin(-0.833*RAD)-Math.sin(LAT*RAD)*Math.sin(dec))/(Math.cos(LAT*RAD)*Math.cos(dec));
  var H=Math.acos(Math.max(-1,Math.min(1,x)))/RAD/15,mediodia=12-LON/15-E/60;
  return [mediodia-H,mediodia+H];}
function momento(){var f=(location.search.match(/[?&]momento=(\w+)/)||[])[1];
  if(f)return f;var d=new Date(),s=sol(d),h=d.getUTCHours()+d.getUTCMinutes()/60;
  if(h>=s[0]-0.6&&h<s[0]+0.9)return 'amanecer';
  if(h>=s[1]-1.1&&h<s[1]+0.5)return 'atardecer';
  return (h>=s[0]&&h<s[1])?'dia':'noche';}
function poner(){c.setAttribute('data-momento',momento());}
poner();setInterval(poner,300000);})();
"""


def _pagina(titulo: str, cuerpo: str, raiz: str, descripcion: str = "", js: str = "", scripts=(),
            ruta: str = "", imagen: str = "", cabeza: str = "") -> str:
    icono_ios = "icono-192.png" if _ICONOS else ("logo.png" if _LOGO else "favicon.svg")
    extra = ""
    if _DISENO["compartir"]:
        extra += X.meta_compartir(_URL, titulo, descripcion, ruta, imagen, _CFG.get("titulo_web") or "") + "\n"
    if _DISENO["instalable"]:
        extra += (f'<link rel="manifest" href="{raiz}manifest.webmanifest?v={_VERSION_RECURSOS}">\n'
                  f'<meta name="apple-mobile-web-app-capable" content="yes">\n'
                  f'<meta name="apple-mobile-web-app-title" content="{e(_CFG.get("titulo_web"))}">\n')
    js_inst = X.js_instalar(raiz) if _DISENO["instalable"] and not _PREVIA else ""
    tema_def = {"claro": "claro", "oscuro": "oscuro"}.get(_DISENO["modo"], "")
    tema_attr = f' data-tema="{tema_def}"' if tema_def else ""
    tema_js = ("<script>(function(){var t;try{t=localStorage.getItem('pueblos-tema')}catch(e){}"
               "if(t==='claro'||t==='oscuro')document.documentElement.setAttribute('data-tema',t);})();</script>"
               if _DISENO["boton_tema"] else "")
    boton_tema = (f'<button class="boton-tema" type="button" data-def="{tema_def}" aria-label="Cambiar a modo oscuro" '
                  f'title="Claro / oscuro">☾</button>' if _DISENO["boton_tema"] else "")
    js_fondo = (JS_TEMA if _DISENO["boton_tema"] else "") + (JS_CIELO if _DISENO["cielo_hora"] else "") \
        + (NV.JS if _DISENO["navidad"] else "")
    return f"""<!doctype html>
<html lang="es"{tema_attr}>
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(titulo)}</title>
<meta name="description" content="{e(descripcion)}">
<meta name="theme-color" content="{D.color_tema(_DISENO)}">
<meta name="color-scheme" content="{ {'claro': 'light', 'oscuro': 'dark'}.get(_DISENO['modo'], 'light dark') if not _DISENO['boton_tema'] else 'light dark' }">
{tema_js}
<link rel="icon" href="{raiz}{'logo.png' if _LOGO else 'favicon.svg'}?v={_VERSION_RECURSOS}">
<link rel="apple-touch-icon" href="{raiz}{icono_ios}?v={_VERSION_RECURSOS}">
{extra}
{D.enlace_fuentes(_DISENO)}
{MQ.FUENTES.get(_DISENO["maqueta"], "")}
{cabeza}
<link rel="stylesheet" href="{raiz}estilo.css?v={_VERSION_RECURSOS}">
</head>
<body class="m-{_DISENO['maqueta']}">
{boton_tema}
{cuerpo}
{''.join(f'<script src="{raiz}{x}?v={_VERSION_RECURSOS}"></script>' for x in scripts)}
{f'<script>{js}</script>' if js else ''}
{f'<script>{js_fondo}</script>' if js_fondo else ''}
{f'<script>{js_inst}</script>' if js_inst else ''}
{_script_previa(raiz) if _PREVIA else ''}
</body>
</html>
"""


def credito_texto(f: dict) -> str:
    c = f.get("credito") or {}
    return f"Foto: {c.get('autor', '')} · {c.get('licencia', '')} · {c.get('origen') or 'Wikimedia Commons'}" if c else ""


def credito_html(f: dict) -> str:
    c = f.get("credito") or {}
    if not c:
        return ""
    lic = e(c.get("licencia"))
    if c.get("url_licencia"):
        lic = f'<a href="{e(c["url_licencia"])}">{lic}</a>'
    return (f'Foto: <a href="{e(c.get("fuente"))}">{e(c.get("autor"))}</a> · {lic}'
            f'<span class="c-origen"> · {e(c.get("origen") or "Wikimedia Commons")}</span>')


def _pie(cfg) -> str:
    autor = f" · {e(cfg.get('autor'))}" if cfg.get("autor") else ""
    return (f'<footer><div class="envoltorio">{e(cfg.get("titulo_web"))}{autor} · '
            f'Textos de <a href="https://es.wikipedia.org">Wikipedia</a> con licencia '
            f'<a href="https://creativecommons.org/licenses/by-sa/4.0/deed.es">CC BY-SA 4.0</a> · '
            f'Algunas fotos son de <a href="https://commons.wikimedia.org">Wikimedia Commons</a>; '
            f'su autor y licencia figuran junto a cada una · Mapa: <a href="https://github.com/martgnz/es-atlas">es-atlas</a> · Actualizado el {fecha_larga(time.strftime("%Y-%m-%d"))}'
            f'{X.BOTON_INSTALAR if _DISENO["instalable"] else ""}</div></footer>')


# sello de «Los Pueblos más Bonitos de España» (medalla con estrella y cintas; no es el logo oficial)
SELLO_BONITO = ('<svg class="sello-ico" viewBox="0 0 24 24" aria-hidden="true">'
                '<path d="M8.6 13l-2.2 6 3-1.3 1.6 2.3 1.8-5zM15.4 13l2.2 6-3-1.3-1.6 2.3-1.8-5z" fill="#c0442a"/>'
                '<circle cx="12" cy="9.5" r="7.2" fill="#e0b23e" stroke="#b27f22" stroke-width="1"/>'
                '<circle cx="12" cy="9.5" r="5.2" fill="none" stroke="#f3e2a7" stroke-width=".8"/>'
                '<path d="M12 5.2l1.35 2.73 3.01.44-2.18 2.12.51 3-2.69-1.42-2.69 1.42.51-3-2.18-2.12 3.01-.44z" fill="#fff8e6"/>'
                '</svg>')

# sello de «Pueblos Mágicos de España» (una estrella/destello propio; no es el logo oficial)
SELLO_MAGICO = ('<svg class="sello-ico magico-ico" viewBox="0 0 24 24" aria-hidden="true">'
                '<circle cx="12" cy="12" r="11" fill="#6c3fb3"/>'
                '<path d="M12 3.6l1.9 5.3 5.3 1.9-5.3 1.9L12 18l-1.9-5.3L4.8 10.8l5.3-1.9z" fill="#f4e9ff"/>'
                '<circle cx="18" cy="6" r="1.3" fill="#f4e9ff"/><circle cx="6.2" cy="17" r="1" fill="#f4e9ff"/>'
                '</svg>')


# ---------------------------------------------------------------------------- índice
def _ficha(p: dict, junta: bool = False) -> str:
    buscar = normalizar(f"{p['nombre']} {p['provincia']} {p['comunidad']}")
    pendiente = p.get("estado") == "pendiente"
    lugar = p["provincia"] or p["comunidad"]
    if p.get("portada"):
        cuerpo = f'<img src="pueblos/{e(p["slug"])}/mini/{e(p["portada"])}" alt="" loading="lazy">'
        clase = ""
    else:
        cuerpo = f'<span class="inicial">{e(p["nombre"][:1])}</span>'
        clase = " nofoto"
    if pendiente:
        visita = "Por visitar"
    elif p.get("fechas_visita"):
        visita = fecha_corta(p["fechas_visita"][-1])
    else:
        visita = "Visitado"
    if junta:     # todas seguidas: arriba la comunidad y, junto a la fecha, la provincia
        lugar = p["comunidad"] or lugar
        if p["provincia"] and normalizar(p["provincia"]) != normalizar(p["comunidad"] or ""):
            visita += f' · {p["provincia"]}'
    cinta = f'<span class="cinta">{e(lugar)}</span>' if lugar else ""
    sellos = ""
    if p.get("bonito"):
        sellos += f'<span class="sello-mini" title="Uno de los Pueblos más Bonitos de España">{SELLO_BONITO}</span>'
    if p.get("magico"):
        sellos += f'<span class="sello-mini magico" title="Pueblo Mágico de España">{SELLO_MAGICO}</span>'
    if sellos:
        sellos = f'<div class="sellos">{sellos}</div>'
    return (f'<a class="ficha{clase}{" pend" if pendiente else ""}" href="pueblos/{e(p["slug"])}/index.html" data-buscar="{e(buscar)}" data-c="{e(p["comunidad"] or "Sin clasificar")}">'
            f'{cuerpo}{cinta}{sellos}<div class="pie"><h4>{e(p["nombre"])}</h4>'
            f'<p>{e(visita)}</p></div></a>')


def _datos_mapa(visitados: list, pendientes: list) -> dict:
    prov, pend, lista = {}, {}, []
    for p in sorted(visitados, key=lambda x: x.get("fechas_visita")[-1] if x.get("fechas_visita") else ""):
        pid = p.get("_prov")
        if pid:
            info = prov.setdefault(pid, {"n": 0, "foto": ""})
            info["n"] += 1
            if p.get("portada"):      # la foto del pueblo visitado más reciente
                info["foto"] = f"pueblos/{p['slug']}/mini/{p['portada']}"
    for p in pendientes:
        if p.get("_prov"):
            pend[p["_prov"]] = pend.get(p["_prov"], 0) + 1
    for p in visitados + pendientes:
        lista.append({"nombre": p["nombre"], "slug": p["slug"], "url": f"pueblos/{p['slug']}/index.html",
                      "lat": p.get("lat"), "lon": p.get("lon"), "prov": p.get("_prov"),
                      "estado": p.get("estado", "visitado"),
                      "fecha": fecha_corta(p["fechas_visita"][-1]) if p.get("fechas_visita") else ""})
    return {"prov": prov, "pend": pend, "pueblos": lista}


def _indice(pueblos: list, cfg, pendientes=(), rutas=()) -> str:
    pendientes = list(pendientes)
    por_com = {}
    for p in pueblos:
        por_com.setdefault(p["comunidad"] or "Sin clasificar", {}).setdefault(
            p["provincia"] or p["comunidad"] or "Sin provincia", []).append(p)
    prov_visitadas = {p["_prov"] for p in pueblos if p.get("_prov")}
    total_prov = len(mapa.provincias())
    comunidades = sorted(por_com, key=_orden_comunidad)

    chips = ['<button data-c="" aria-pressed="true">Todas</button>'] + [
        f'<button data-c="{e(c)}" aria-pressed="false">{e(c)}</button>' for c in comunidades]

    secciones = []
    for c in comunidades:
        provs = por_com[c]
        total = sum(len(v) for v in provs.values())
        todos = [p for prov in sorted(provs, key=normalizar)
                 for p in sorted(provs[prov], key=lambda x: normalizar(x["nombre"]))]
        fichas = "".join(_ficha(p) for p in todos)
        secciones.append(
            f'<section class="comunidad" id="{slugify(c)}" data-comunidad="{e(c)}">'
            f'<h2>{e(c)} <small>{total} {"pueblo" if total == 1 else "pueblos"}</small></h2>'
            f'<div class="rejilla">{fichas}</div></section>')

    if _DISENO["maqueta"] == "clasica" and pueblos:
        # una sola rejilla, del último visitado al primero; las comunidades se eligen con los botones
        orden = sorted(sorted(pueblos, key=lambda x: normalizar(x["nombre"])),
                       key=lambda x: max(x.get("fechas_visita") or [""]), reverse=True)
        secciones = [f'<section class="comunidad todas" id="pueblos"><h2>Todos los pueblos '
                     f'<small class="cuantos">{len(orden)} {"pueblo" if len(orden) == 1 else "pueblos"}</small></h2>'
                     f'<div class="rejilla">{"".join(_ficha(p, True) for p in orden)}</div></section>']

    porcentaje = round(100 * len(prov_visitadas) / total_prov) if total_prov else 0
    datos = json.dumps(_datos_mapa(pueblos, pendientes), ensure_ascii=False).replace("</", "<\\/")
    hay_pend = bool(pendientes)
    seccion_mapa = f"""
<section class="mapa-sec envoltorio banda" id="mapa">
  <div class="mapa-cab">
    <div><h2>Mi mapa de España</h2>
      <p>Cada provincia se destapa con una foto cuando la visito.</p></div>
    <div class="progreso"><div class="barra"><i data-w="{porcentaje}%"></i></div>
      <small>{len(prov_visitadas)} de {total_prov} provincias destapadas · {porcentaje}%</small></div>
  </div>
  <div class="mapa-marco">
    <div class="mapa-pie">
      <span><i class="muestra m-vis"></i>Visitado</span>
      {'<span><i class="muestra m-pen"></i>Por visitar</span>' if hay_pend else ''}
      <span><i class="muestra m-tap"></i>Sin destapar</span>
      {'<label><input type="checkbox" id="ver-pendientes" checked> Mostrar lo que me queda</label>' if hay_pend else ''}
    </div>
    <div class="panel-prov" aria-live="polite"></div>
  </div>
  <script type="application/json" id="datos-mapa">{datos}</script>
</section>"""

    seccion_pend = ""
    if pendientes:
        fichas = "".join(_ficha(p) for p in sorted(pendientes, key=lambda x: normalizar(x["nombre"])))
        seccion_pend = (f'<section class="pendientes" id="por-visitar"><h2>Próximos destinos</h2>'
                        f'<p>{len(pendientes)} {"pueblo" if len(pendientes) == 1 else "pueblos"} en mi lista de pendientes.</p>'
                        f'<div class="rejilla">{fichas}</div>{X.bloque_rutas(pendientes) if _DISENO["rutas"] else ""}</section>')

    textos = f"""
  <div class="marca">{'<img src="logo.png" alt="">' if _LOGO else ''}<div class="sello">Cuaderno de viaje</div></div>
  <h1>{e(cfg.get('titulo_web'))}</h1>
  <p>{e(cfg.get('subtitulo_web'))}</p>
  <div class="cifras">
    <div>{len(pueblos)}<span>{'pueblo' if len(pueblos) == 1 else 'pueblos'}</span></div>
    <div>{len(prov_visitadas)}<span>de {total_prov} provincias</span></div>
    <div>{len(por_com)}<span>{'comunidad' if len(por_com) == 1 else 'comunidades'}</span></div>
    {f'<div>{len(pendientes)}<span>por visitar</span></div>' if pendientes else ''}
  </div>"""
    con_foto = [p for p in sorted(pueblos, key=lambda x: (x.get("fechas_visita") or [""])[-1], reverse=True) if p.get("portada")]
    estilo = _DISENO["cabecera"]
    if estilo in ("foto", "collage") and not con_foto:
        estilo = "dibujo"
    if estilo == "mapa" and not _DISENO["mostrar_mapa"]:
        estilo = "dibujo"
    if estilo == "mapa":
        cabecera = (f'<header class="cabecera con-mapa"><div class="envoltorio">{textos}</div>'
                    f'{seccion_mapa}</header>')
        seccion_mapa = ""        # ya está arriba, de protagonista
    elif estilo == "foto":
        fotos = [{"src": f"pueblos/{p['slug']}/fotos/{p['portada']}", "nombre": p["nombre"],
                  "url": f"pueblos/{p['slug']}/index.html"} for p in con_foto[:40]]
        lista = json.dumps(fotos, ensure_ascii=False).replace("</", "<\\/")
        cabecera = (f'<header class="cabecera con-foto"><img id="foto-cab" src="{e(fotos[0]["src"])}" alt="">'
                    f'<div class="envoltorio">{textos}</div>'
                    f'<div class="pie-foto">En la foto: <a id="foto-cab-enlace" href="{e(fotos[0]["url"])}">{e(fotos[0]["nombre"])}</a></div>'
                    f'<script type="application/json" id="fotos-cab">{lista}</script></header>')
    elif estilo == "collage":
        figuras = "".join(f'<figure><img src="pueblos/{e(p["slug"])}/mini/{e(p["portada"])}" alt="" loading="lazy">'
                          f'<figcaption>{e(p["nombre"])}</figcaption></figure>' for p in con_foto[:5])
        cabecera = (f'<header class="cabecera con-collage"><div class="envoltorio"><div>{textos}</div>'
                    f'<div class="collage" aria-hidden="true">{figuras}</div></div></header>')
    elif estilo == "sencilla":
        cabecera = f'<header class="cabecera sencilla"><div class="envoltorio">{textos}</div></header>'
    else:
        nv = _DISENO["navidad"]
        cabecera = f"""<header class="cabecera con-dibujo"><div class="envoltorio">{textos}
</div>
  <div class="paisaje" aria-hidden="true"><svg viewBox="0 96 1440 204" preserveAspectRatio="xMidYMax meet">
    <g class="estrellas"><circle cx="560" cy="52" r="1.3"/><circle cx="690" cy="22" r="1.5"/><circle cx="880" cy="58" r="1.2"/><circle cx="1000" cy="14" r="1.6"/><circle cx="1130" cy="62" r="1.3"/><circle cx="1240" cy="24" r="1.5"/><circle cx="1350" cy="66" r="1.2"/><circle cx="140" cy="100" r="1.6"/><circle cx="260" cy="130" r="1.2"/><circle cx="420" cy="96" r="1.4"/><circle cx="610" cy="112" r="1.1"/>
      <circle cx="760" cy="98" r="1.6"/><circle cx="930" cy="126" r="1.2"/><circle cx="1010" cy="100" r="1.4"/><circle cx="1290" cy="104" r="1.6"/><circle cx="1380" cy="130" r="1.1"/></g>
    <path class="montana" d="M0 130 L120 102 L210 124 L320 100 L440 126 L560 106 L690 128 L800 104 L930 122 L1050 100 L1180 126 L1300 104 L1440 122 V300 H0Z"/>
    <circle class="astro" cx="1150" cy="138" r="38"/>
    <g class="nubes"><ellipse cx="320" cy="122" rx="70" ry="12"/><ellipse cx="380" cy="112" rx="50" ry="10"/><ellipse cx="900" cy="104" rx="60" ry="10"/></g>{NV.CIELO if nv else ""}
    <path class="colina1" d="M0 190 C180 120 300 150 460 120 C620 90 760 150 900 118 C1060 82 1220 130 1440 100 V300 H0Z"/>
    <path class="colina2" d="M0 220 C200 170 380 200 560 175 C760 148 920 205 1100 178 C1260 155 1360 185 1440 170 V300 H0Z"/>
    <g transform="translate(560 120)">
      <rect class="pared" x="120" y="20" width="34" height="110"/><path class="tejado" d="M114 22 L137 -14 L160 22Z"/>
      <rect class="campana" x="131" y="34" width="12" height="16" rx="6"/>
      <rect class="pared2" x="154" y="70" width="90" height="60"/><path class="tejado" d="M150 72 L199 40 L248 72Z"/>
      <rect class="puerta" x="190" y="96" width="16" height="34" rx="8"/>
      <rect class="pared" x="0" y="80" width="70" height="50"/><path class="tejado2" d="M-6 82 L35 52 L76 82Z"/>
      <rect class="ventana" x="12" y="96" width="12" height="14"/><rect class="ventana" x="44" y="96" width="12" height="14"/>
      <rect class="pared2" x="62" y="96" width="58" height="34"/><path class="tejado3" d="M58 98 L91 74 L124 98Z"/>
      <rect class="pared" x="250" y="88" width="64" height="42"/><path class="tejado2" d="M244 90 L282 64 L320 90Z"/>
      <rect class="chimenea" x="298" y="54" width="10" height="20" rx="1.3"/><rect class="chimenea" x="295" y="51" width="16" height="5" rx="2"/>
      <g class="humo"><circle cx="303" cy="47" r="6"/><circle cx="303" cy="47" r="7"/><circle cx="303" cy="47" r="5.5"/><circle cx="303" cy="47" r="6.5"/><circle cx="303" cy="47" r="7"/><circle cx="303" cy="47" r="6"/></g>
      <rect class="ventana" x="264" y="102" width="11" height="13"/><rect class="ventana" x="290" y="102" width="11" height="13"/>
      <rect class="pared2" x="318" y="100" width="48" height="30"/><path class="tejado3" d="M314 102 L342 82 L370 102Z"/>
      <rect class="ventana" x="336" y="110" width="10" height="11"/>
      <rect class="pared2" x="-70" y="104" width="66" height="26"/><path class="tejado3" d="M-74 106 L-37 86 L0 106Z"/>
      <rect class="tronco" x="-99" y="108" width="6" height="24" rx="2"/>
      <circle class="arbol" cx="-96" cy="100" r="18"/><circle class="arbol" cx="-112" cy="110" r="12"/><circle class="arbol" cx="-80" cy="110" r="12"/><circle class="arbol" cx="-96" cy="86" r="13"/>
      <rect class="tronco" x="389" y="106" width="6" height="26" rx="2"/>
      <circle class="arbol" cx="392" cy="96" r="19"/><circle class="arbol" cx="375" cy="108" r="13"/><circle class="arbol" cx="409" cy="108" r="13"/><circle class="arbol" cx="392" cy="80" r="14"/>
      <circle class="arbol" cx="-42" cy="126" r="10"/><circle class="arbol" cx="-30" cy="129" r="7"/>{NV.PUEBLO if nv else ""}
    </g>
    <path class="colina3" d="M0 260 C240 225 420 262 640 238 C860 214 1040 262 1240 236 C1330 225 1400 232 1440 228 V300 H0Z"/>
    <g class="arbol"><circle cx="118" cy="252" r="13"/><circle cx="138" cy="256" r="9"/><circle cx="96" cy="258" r="8"/>
      <circle cx="1328" cy="250" r="13"/><circle cx="1308" cy="256" r="9"/><circle cx="1352" cy="257" r="8"/></g>
    <path class="camino" d="M700 300 C720 270 690 255 740 238"/>{NV.SUELO if nv else ""}
    <path class="suelo" d="M0 300 V285 C300 270 600 292 900 280 C1150 270 1300 288 1440 282 V300Z"/>
  </svg></div>{NV.NIEVE if nv else ""}
</header>"""
    lista_pueblos = f"""<nav class="filtros" aria-label="Filtros"><div class="envoltorio">
  <input id="buscar" type="search" placeholder="Buscar un pueblo, provincia…" aria-label="Buscar">
  <div class="chips">{''.join(chips)}</div>
</div></nav>
<main class="envoltorio">
{''.join(secciones) or '<p class="vacio">Todavía no hay pueblos visitados.</p>'}
<p class="vacio" id="nada" hidden>No hay pueblos que coincidan.</p>
{seccion_pend}
</main>"""
    if not _DISENO["mostrar_mapa"]:
        seccion_mapa = ""
    if _DISENO["fiestas"]:
        lista_pueblos = X.seccion_proximas(pueblos + list(pendientes)) + lista_pueblos
    ultima = X.bloque_ultima(pueblos, fecha_larga) if _DISENO["ultima_visita"] else ""
    cola = [X.cronologia(pueblos)] if _DISENO["cronologia"] else []
    if _DISENO["mapa_primero"]:
        medio = [seccion_mapa, ultima, lista_pueblos] + cola   # el mapa, de protagonista justo tras la cabecera
    else:
        medio = [ultima, lista_pueblos, seccion_mapa] + cola
    acceso_rutas = (f'<aside class="rutas-acceso"><div class="envoltorio"><a href="rutas/index.html">'
                    f'<span class="ra-ico">{SELLO_RUTA}</span>'
                    f'<span class="ra-txt"><b>Rutas míticas de España</b>'
                    f'<small>grandes caminos del país, parada a parada</small></span>'
                    f'<span class="ra-flecha" aria-hidden="true">→</span></a></div></aside>') if rutas else ""
    cuerpo = f"""
{cabecera}
{acceso_rutas}
{''.join(medio)}
{_pie(cfg)}"""
    desc = cfg.get("subtitulo_web") or ""
    resumen = f"{len(pueblos)} {'pueblo' if len(pueblos) == 1 else 'pueblos'} en {len(prov_visitadas)} " \
              f"{'provincia' if len(prov_visitadas) == 1 else 'provincias'}"
    return _pagina(cfg.get("titulo_web"), cuerpo, "", f"{desc} · {resumen}" if desc else resumen,
                   JS_INDICE + JS_MAPA + JS_CABECERA + (X.JS_FIESTAS if _DISENO["fiestas"] else "") + X.JS_ULTIMA,
                   scripts=("js/d3.min.js", "js/d3-composite-projections.min.js", "js/provincias.js"),
                   ruta="", imagen="compartir.jpg" if (_IMG_PORTADA) else "")


# ---------------------------------------------------------------------------- pueblo
def _pagina_pueblo(p: dict, anterior, siguiente, cfg) -> str:
    w = p.get("wiki") or {}
    lugar = " · ".join(x for x in (p["provincia"], p["comunidad"]) if x and x != p["nombre"])
    if p["provincia"] == p["comunidad"]:
        lugar = p["comunidad"]
    visitas = p.get("fechas_visita") or []
    if len(visitas) == 1:
        txt_visitas = f"Visitado {con_articulo(visitas[0])}"
    elif visitas:
        txt_visitas = f"{len(visitas)} visitas · la última {con_articulo(visitas[-1])}"
    else:
        txt_visitas = "Visitado"
    if p.get("estado") == "pendiente":
        txt_visitas = ""
    volver = (f'../../index.html#por-visitar' if p.get("estado") == "pendiente"
              else '../../index.html#pueblos' if _DISENO["maqueta"] == "clasica"
              else f'../../index.html#{slugify(p["comunidad"] or "Sin clasificar")}')

    if p.get("portada"):
        heroe = (f'<header class="heroe"><img src="fotos/{e(p["portada"])}" alt="{e(p["nombre"])}">')
    else:
        heroe = '<header class="heroe sin-foto">'
    portada = next((f for f in p.get("fotos", []) if f["archivo"] == p.get("portada")), None)
    credito_portada = (f'<div class="credito-heroe" title="{e(credito_texto(portada))}">{credito_html(portada)}</div>'
                       if portada and portada.get("credito") else "")
    heroe += (f'<a class="volver" href="{volver}">← Todos los pueblos</a><div class="envoltorio">'
              f'<div class="lugar">{e(lugar)}</div><h1>{e(p["nombre"])}</h1>'
              f'<div class="visitas">{e(txt_visitas)}</div>'
              f'{f"<div class=sello-bonito>{SELLO_BONITO} Uno de los Pueblos más Bonitos de España</div>" if p.get("bonito") else ""}'
              f'{f"<div class=\"sello-bonito magico\">{SELLO_MAGICO} Pueblo Mágico de España</div>" if p.get("magico") else ""}'
              f'{"<span class=etiqueta-pend>Por visitar</span>" if p.get("estado") == "pendiente" else ""}'
              f'{X.tiempo_mini(p.get("lat"), p.get("lon")) if _DISENO["tiempo"] else ""}'
              f'</div>{credito_portada}</header>')

    principal = []
    if p.get("notas", "").strip():
        principal.append(X.bloque_notas(p, cfg.get("autor") or "", txt_visitas, _DISENO["notas_a_mano"]))
    hay_ia = bool(p.get("texto_ia", "").strip())
    if hay_ia:
        principal.append(f'<section><h2>Sobre {e(p["nombre"])}</h2>{parrafos(p["texto_ia"])}'
                         f'<p class="nota-ia">Texto redactado con ayuda de IA a partir de Wikipedia.</p></section>')
    if w.get("extracto"):
        # si ya hay texto de IA (que se escribe a partir de Wikipedia), el extracto se pliega
        # para no repetir lo mismo dos veces; si no hay texto de IA, se muestra abierto.
        if hay_ia:
            principal.append(f'<section class="wiki"><details><summary>Lo que cuenta Wikipedia</summary>'
                             f'{parrafos(w["extracto"])}</details></section>')
        else:
            principal.append(f'<section class="wiki">{parrafos(w["extracto"])}</section>')
    otra = w.get("extracto_otro") or {}
    if otra.get("texto"):
        traducido = bool(otra.get("texto_es"))
        nota = (f'Traducido de la <a href="{e(otra.get("url"))}">Wikipedia en {e(otra["idioma"])}</a> (CC BY-SA 4.0).'
                if traducido else f'De la <a href="{e(otra.get("url"))}">Wikipedia en {e(otra["idioma"])}</a> (CC BY-SA 4.0).')
        lang = "" if traducido else f' lang="{e(otra.get("lengua"))}"'
        principal.append(f'<section class="wiki otra-wiki"{lang}>'
                         f'<details{" open" if not w.get("extracto") else ""}><summary>Más sobre {e(p["nombre"])}</summary>'
                         f'{parrafos(otra.get("texto_es") or otra["texto"])}<p class="fuente">{nota}</p></details></section>')
    if _DISENO["fiestas"]:
        from .fiestas import del_pueblo
        principal.append(X.bloque_fiestas(del_pueblo(p), p["nombre"]))
    if w.get("que_ver") and _DISENO["mostrar_extra"]:
        tarjetas = []
        for lugar in w["que_ver"]:
            img = ""
            if lugar.get("imagen"):
                c = lugar.get("credito") or {}
                img = (f'<img src="{e(lugar["imagen"])}" alt="" loading="lazy">'
                       f'<small class="credito">Foto: {e(c.get("autor"))} · {e(c.get("licencia"))}</small>')
            coords = (f' data-lat="{lugar["lat"]}" data-lon="{lugar["lon"]}"' if lugar.get("lat") is not None else "")
            tarjetas.append(f'<a class="lugar{" sin-img" if not img else ""}" href="{e(lugar.get("url"))}" target="_blank" '
                            f'rel="noopener" data-ficha="1"{coords}>{img}<b>{e(lugar["nombre"])}</b></a>')
        principal.append(f'<section class="que-ver"><h2>Qué ver</h2><div class="lugares">{"".join(tarjetas)}</div>'
                         f'<p class="fuente">Lugares de interés de Wikidata{" y OpenStreetMap" if any(l.get("fuente") == "OpenStreetMap" for l in w["que_ver"]) else ""}; '
                         'fotos de Wikimedia Commons. Pulsa uno para ver su ficha.</p></section>')
    if w.get("secciones") and _DISENO["mostrar_extra"]:
        iconos = {"historia": "📜", "patrimonio": "🏛", "fiestas": "🎉", "gastronomia": "🍲", "cultura": "🎭",
                  "leyendas": "🗝", "naturaleza": "🌿", "personajes": "👤"}
        bloques = "".join(
            f'<details><summary><span>{iconos.get(sec.get("clave"), "•")}</span> {e(sec["titulo"])}</summary>'
            f'{parrafos(sec["texto"])}</details>' for sec in w["secciones"])
        fuente = f' <a href="{e(w.get("url"))}">Artículo completo en Wikipedia</a> (CC BY-SA 4.0).' if w.get("url") else ""
        principal.append(f'<section class="saber-mas"><h2>Para saber más</h2>{bloques}'
                         f'<p class="fuente">Fragmentos de Wikipedia.{fuente}</p></section>')
    if (w.get("guia") or {}).get("secciones") and _DISENO["mostrar_extra"]:
        principal.append(X.bloque_guia(w["guia"]))
    if not principal:
        principal.append('<section><p class="wiki">Todavía no hay texto sobre este pueblo.</p></section>')

    filas = []
    if p["provincia"]:
        filas.append(("Provincia", p["provincia"]))
    if p["comunidad"] and p["comunidad"] != p["provincia"]:
        filas.append(("Comunidad", p["comunidad"]))
    if w.get("poblacion"):
        anio = f" ({w['poblacion_anio']})" if w.get("poblacion_anio") else ""
        filas.append(("Población", f"{numero(w['poblacion'])} hab.{anio}"))
    if w.get("altitud") is not None and w.get("altitud") != "":
        filas.append(("Altitud", f"{numero(w['altitud'])} m"))
    if w.get("superficie"):
        filas.append(("Superficie", f"{str(w['superficie']).replace('.', ',')} km²"))
    if w.get("gentilicio"):
        filas.append(("Gentilicio", w["gentilicio"]))
    if w.get("patron"):
        filas.append(("Patrón", w["patron"]))
    for etiqueta, valor in (w.get("mas_datos") or [])[:6]:
        filas.append((etiqueta, valor))
    if visitas:
        filas.append(("Visitas", str(len(visitas))))
    dl = "".join(f"<dt>{e(a)}</dt><dd>{e(b)}</dd>" for a, b in filas)
    enlaces = []
    if p.get("lat") is not None:
        enlaces.append(f'<a href="https://www.openstreetmap.org/?mlat={p["lat"]}&mlon={p["lon"]}#map=14/{p["lat"]}/{p["lon"]}">Ver en el mapa</a>')
    if w.get("web"):
        enlaces.append(f'<a href="{e(w["web"])}">Web oficial</a>')
    if w.get("url"):
        enlaces.append(f'<a href="{e(w["url"])}">Artículo en Wikipedia</a>')
    escudo = f'<img class="escudo" src="{e(w["escudo"])}" alt="Escudo de {e(p["nombre"])}" loading="lazy">' if w.get("escudo") else ""
    extra_lateral = ""
    extra_lateral += X.bloque_oficial(w.get("oficial"))
    if _DISENO["mapa_pueblo"]:
        extra_lateral += X.bloque_mapa(p.get("lat"), p.get("lon"), p["nombre"])
    if _DISENO["cercanos"]:
        extra_lateral += X.bloque_cercanos(p.get("_cerca"))
    aside = (f'<div class="lateral"><aside class="datos">{escudo}{X.chips_distinciones(w.get("distinciones"))}<dl>{dl}</dl>'
             f'<div class="enlaces">{"".join(enlaces)}</div></aside>{extra_lateral}</div>')

    galeria = ""
    if p.get("fotos"):
        items = []
        for f in p["fotos"]:
            pie = f.get("pie") or (fecha_larga(f["fecha"]) if f.get("fecha") else "")
            if f.get("credito"):
                pie = " · ".join(x for x in (f.get("pie"), credito_texto(f)) if x)
            cap = f"<figcaption>{e(f['pie'])}</figcaption>" if f.get("pie") else ""
            if f.get("credito"):
                cap = (f"<figcaption>{e(f['pie']) + '<br>' if f.get('pie') else ''}"
                       f"<span class=\"credito\">{credito_html(f)}</span></figcaption>")
            items.append(f'<figure><a class="ampliar" href="fotos/{e(f["archivo"])}" data-pie="{e(pie)}">'
                         f'<img src="mini/{e(f["archivo"])}" alt="{e(f.get("pie") or p["nombre"])}" loading="lazy"></a>'
                         f'{cap}</figure>')
        galeria = (f'<section class="galeria envoltorio"><h2>Fotos <small style="font:500 15px var(--f-texto);color:var(--tinta-2)">'
                   f'{len(p["fotos"])}</small></h2><div class="mosaico">{"".join(items)}</div></section>'
                   '<div class="visor" role="dialog" aria-label="Foto"><button class="cerrar" aria-label="Cerrar">✕</button>'
                   '<button class="ant" aria-label="Anterior">‹</button><img alt=""><button class="sig" aria-label="Siguiente">›</button><p></p></div>')

    vecinos = '<nav class="vecinos envoltorio">'
    vecinos += (f'<a href="../{e(anterior["slug"])}/index.html"><small>← Anterior</small>{e(anterior["nombre"])}</a>'
                if anterior else "<span></span>")
    vecinos += (f'<a href="../{e(siguiente["slug"])}/index.html" style="text-align:right"><small>Siguiente →</small>{e(siguiente["nombre"])}</a>'
                if siguiente else "<span></span>")
    vecinos += "</nav>"

    cuerpo = (f'{heroe}<div class="cuerpo envoltorio"><div>{"".join(principal)}</div>{aside}</div>'
              f'{galeria}{vecinos}{_pie(cfg)}')
    desc = (w.get("extracto") or p.get("texto_ia") or "")[:160]
    imagen = f'pueblos/{p["slug"]}/compartir.jpg' if p.get("_img_compartir") else (
        f'pueblos/{p["slug"]}/fotos/{p["portada"]}' if p.get("portada") else "")
    return _pagina(f'{p["nombre"]} · {cfg.get("titulo_web")}', cuerpo, "../../", desc,
                   JS_VISOR + (X.JS_TIEMPO if _DISENO["tiempo"] else "") + (X.JS_FIESTAS if _DISENO["fiestas"] else "")
                   + (X.JS_FICHA_LUGAR if w.get("que_ver") and _DISENO["mostrar_extra"] else ""),
                   cabeza=X.FUENTE_MANO if p.get("notas", "").strip() else "",
                   ruta=f'pueblos/{p["slug"]}/', imagen=imagen)


# ---------------------------------------------------------------------------- rutas míticas
# brújula/estrella de los caminos; marca del cuaderno para las rutas (dibujo propio)
SELLO_RUTA = ('<svg class="sello-ico ruta-ico" viewBox="0 0 24 24" aria-hidden="true">'
              '<circle cx="12" cy="12" r="10.5" fill="none" stroke="currentColor" stroke-width="1.3"/>'
              '<path d="M12 3.5l1.9 6.6 6.6 1.9-6.6 1.9L12 20.5l-1.9-6.6L3.5 12l6.6-1.9z" fill="currentColor"/>'
              '</svg>')


def cargar_rutas(carpeta_datos=None) -> list:
    """Lee las rutas míticas. Primero las editables del usuario (datos/rutas.json, que gestiona
    el panel); si no las hay, la semilla que viene con el programa (nucleo/rutas.json)."""
    archivo = None
    if carpeta_datos:
        c = Path(carpeta_datos) / "rutas.json"
        if c.exists():
            archivo = c
    if archivo is None:
        b = Path(__file__).with_name("rutas.json")
        if b.exists():
            archivo = b
    if archivo is None:
        return []
    try:
        datos = json.loads(archivo.read_text(encoding="utf-8"))
        return [r for r in datos.get("rutas", []) if r.get("slug") and r.get("hitos")]
    except Exception:
        return []


def _emparejar_hito(hito: dict, por_nombre: dict) -> dict:
    """Busca entre los pueblos visitados uno que coincida con el hito (por nombre y, si se puede, provincia)."""
    nombres = [hito.get("nombre", "")] + list(hito.get("alias", []))
    for nombre in nombres:
        for cand in por_nombre.get(normalizar(nombre), []):
            prov_h = normalizar(hito.get("provincia", ""))
            prov_c = normalizar(cand.get("provincia", ""))
            if not prov_h or not prov_c or prov_h == prov_c:
                return cand
    return None


def _ruta_marca(ruta: list) -> dict:
    """Cuenta cuántos hitos de la ruta ya están visitados."""
    return {"total": len(ruta["hitos"]),
            "tengo": sum(1 for h in ruta["hitos"] if h.get("_pueblo"))}


def _preparar_rutas(rutas: list, visitados: list) -> list:
    """Enlaza cada hito con el pueblo visitado que le corresponda (si lo hay)."""
    por_nombre = {}
    for p in visitados:
        por_nombre.setdefault(normalizar(p["nombre"]), []).append(p)
    for ruta in rutas:
        for h in ruta["hitos"]:
            h["_pueblo"] = _emparejar_hito(h, por_nombre)
    return rutas


def _tarjeta_ruta(ruta: dict) -> str:
    m = _ruta_marca(ruta)
    coms = ", ".join(ruta.get("comunidades", []))
    extra = f'<span class="r-tengo">{m["tengo"]} ya en mi cuaderno</span>' if m["tengo"] else ""
    return (f'<a class="ruta-tarjeta" href="{e(ruta["slug"])}/index.html">'
            f'<div class="r-marca">{SELLO_RUTA}</div>'
            f'<div class="r-cuerpo"><h3>{e(ruta["nombre"])}</h3>'
            f'<p class="r-sub">{e(ruta.get("subtitulo",""))}</p>'
            f'<p class="r-meta">{len(ruta["hitos"])} paradas · {len(ruta.get("provincias", []))} provincias · {e(coms)}</p>'
            f'{extra}</div><span class="r-flecha" aria-hidden="true">→</span></a>')


def _pagina_rutas(rutas: list, cfg) -> str:
    tarjetas = "".join(_tarjeta_ruta(r) for r in rutas)
    cuerpo = f"""
<header class="ruta-cab banda"><div class="envoltorio">
  <a class="volver" href="../index.html">← Inicio</a>
  <div class="marca"><div class="sello">{SELLO_RUTA} Rutas míticas</div></div>
  <h1>Rutas míticas de España</h1>
  <p>Grandes caminos que cruzan el país. Sigo su trazado y voy marcando los pueblos que ya tengo en el cuaderno.</p>
</div></header>
<main class="envoltorio ruta-lista">
{tarjetas}
</main>
{_pie(cfg)}"""
    return _pagina(f'Rutas míticas · {cfg.get("titulo_web")}', cuerpo, "../",
                   "Grandes rutas históricas de España y los pueblos que he visitado en ellas.",
                   ruta="rutas/")


def _pagina_ruta(ruta: dict, cfg) -> str:
    m = _ruta_marca(ruta)
    chips = "".join(f'<span class="r-chip">{e(c)}</span>' for c in ruta.get("provincias", []))
    paradas = []
    for i, h in enumerate(ruta["hitos"], 1):
        p = h.get("_pueblo")
        if p:
            enlace = f'../../pueblos/{e(p["slug"])}/index.html'
            marca = f'<a class="h-tengo" href="{enlace}">En mi cuaderno →</a>'
            clase = " tengo"
        else:
            marca = ""
            clase = ""
        nota = f'<p class="h-nota">{e(h.get("nota",""))}</p>' if h.get("nota") else ""
        paradas.append(
            f'<li class="hito{clase}"><div class="h-punto"><span>{i}</span></div>'
            f'<div class="h-cuerpo"><h3>{e(h["nombre"])} <small>{e(h.get("provincia",""))}</small></h3>'
            f'{nota}{marca}</div></li>')
    tengo = f'<div>{m["tengo"]}<span>en mi cuaderno</span></div>' if m["tengo"] else ""
    cuerpo = f"""
<header class="ruta-cab banda detalle"><div class="envoltorio">
  <a class="volver" href="../index.html">← Rutas míticas</a>
  <div class="marca"><div class="sello">{SELLO_RUTA} Ruta mítica</div></div>
  <h1>{e(ruta["nombre"])}</h1>
  <p>{e(ruta.get("subtitulo",""))}</p>
  <div class="cifras">
    <div>{len(ruta["hitos"])}<span>paradas</span></div>
    <div>{len(ruta.get("provincias", []))}<span>provincias</span></div>
    <div>{len(ruta.get("comunidades", []))}<span>comunidades</span></div>
    {tengo}
  </div>
</div></header>
<main class="envoltorio ruta-detalle">
  <section class="r-historia">{parrafos(ruta.get("historia",""))}</section>
  <section class="r-provincias"><h2>Por dónde pasa <small>{e(ruta.get("sentido",""))}</small></h2>
    <div class="r-chips">{chips}</div></section>
  <section class="r-itinerario"><h2>El camino, parada a parada</h2>
    <ol class="hitos">{"".join(paradas)}</ol></section>
</main>
{_pie(cfg)}"""
    desc = (ruta.get("resumen") or ruta.get("subtitulo") or "")[:160]
    return _pagina(f'{ruta["nombre"]} · {cfg.get("titulo_web")}', cuerpo, "../../", desc,
                   ruta=f'rutas/{ruta["slug"]}/')


# ---------------------------------------------------------------------------- generar
def _copiar_si_cambia(origen: Path, destino: Path):
    if destino.exists() and destino.stat().st_size == origen.stat().st_size \
            and destino.stat().st_mtime >= origen.stat().st_mtime:
        return
    destino.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(origen, destino)


def generar(almacen: Almacen, cfg, destino: Path, avisar=print) -> int:
    """Crea/actualiza la web en 'destino'. Devuelve el número de pueblos publicados."""
    destino = Path(destino)
    destino.mkdir(parents=True, exist_ok=True)
    todos = [p for p in almacen.listar() if p.get("publicar", True) and p.get("nombre")]
    if not cfg.get("mostrar_pendientes", True):
        todos = [p for p in todos if p.get("estado") != "pendiente"]
    for p in todos:
        p["_prov"] = mapa.provincia_de(p)
    clave = lambda p: (_orden_comunidad(p["comunidad"] or "Sin clasificar"),  # noqa: E731
                       normalizar(p["provincia"]), normalizar(p["nombre"]))
    visitados = sorted((p for p in todos if p.get("estado") != "pendiente"), key=clave)
    pendientes = sorted((p for p in todos if p.get("estado") == "pendiente"), key=clave)
    pueblos = visitados + pendientes   # para anterior/siguiente: primero los visitados

    js = destino / "js"
    js.mkdir(exist_ok=True)
    for f in ("d3.min.js", "d3-composite-projections.min.js"):
        _copiar_si_cambia(Path(__file__).with_name("js") / f, js / f)
    geo_js = js / "provincias.js"   # como script (no JSON) para que funcione también abriendo el archivo en local
    vecinos = mapa.ARCHIVO.with_name("vecinos.geojson")
    contenido = "window.PROVINCIAS_ES=" + mapa.ARCHIVO.read_text(encoding="utf-8") + ";"
    if vecinos.exists():
        contenido += "\nwindow.VECINOS_ES=" + vecinos.read_text(encoding="utf-8") + ";"
    if not geo_js.exists() or geo_js.read_text(encoding="utf-8") != contenido:
        geo_js.write_text(contenido, encoding="utf-8")
    import hashlib
    global _VERSION_RECURSOS, _DISENO, _LOGO, _PREVIA, _URL, _ICONOS, _CFG, _IMG_PORTADA
    _DISENO = D.normalizar(cfg.get("diseno"))
    _CFG = cfg
    _URL = X.url_base(cfg)
    colores = D.PALETAS[_DISENO["paleta"]][2 if _DISENO["modo"] == "oscuro" else 1]
    _PREVIA = bool(cfg.get("_previa"))
    logo = cfg.get("logo_ruta")
    _LOGO = bool(logo and Path(logo).exists())
    if _LOGO:
        _copiar_si_cambia(Path(logo), destino / "logo.png")
    elif (destino / "logo.png").exists():
        (destino / "logo.png").unlink()
    estilo = D.css_final(CSS.strip() + X.CSS + X.CSS_FICHA + X.CSS_FIESTAS + X.CSS_NOTAS + X.CSS_MINI + X.CSS_FUENTES + X.CSS_ULTIMA + X.CSS_RUTAS + CSS_RUTAS_M + (NV.CSS if _DISENO["navidad"] else "") + MQ.CSS, _DISENO)
    for p in pueblos:
        p["_cerca"] = X.cercanos(p, pueblos)
    # web instalable: iconos, manifiesto y service worker (o uno que se borra si la opción está apagada)
    _ICONOS = False
    if _DISENO["instalable"]:
        _ICONOS = X.iconos(destino, Path(logo) if _LOGO else None, colores)
        (destino / "manifest.webmanifest").write_text(
            X.manifiesto(cfg.get("titulo_web") or "Mis pueblos", cfg.get("subtitulo_web") or "", colores, _ICONOS),
            encoding="utf-8")
    elif (destino / "manifest.webmanifest").exists():
        (destino / "manifest.webmanifest").unlink()
    # imágenes para compartir (WhatsApp…)
    _IMG_PORTADA = False
    if _DISENO["compartir"]:
        recientes = sorted((p for p in visitados if p.get("portada")),
                           key=lambda x: (x.get("fechas_visita") or [""])[-1], reverse=True)
        fotos_portada = [almacen.carpeta_pueblo(p["slug"]) / "fotos" / p["portada"] for p in recientes]
        provs = len({p["_prov"] for p in visitados if p.get("_prov")})
        cifras = f"{len(visitados)} {'pueblo' if len(visitados) == 1 else 'pueblos'} · {provs} " \
                 f"{'provincia' if provs == 1 else 'provincias'}"
        _IMG_PORTADA = X.imagen_portada(fotos_portada, destino / "compartir.jpg", cfg.get("titulo_web") or "",
                                        cfg.get("subtitulo_web") or "", cifras, colores)
        for p in pueblos:
            if p.get("portada"):
                p["_img_compartir"] = X.imagen_pueblo(almacen.carpeta_pueblo(p["slug"]) / "fotos" / p["portada"],
                                                      destino / "pueblos" / p["slug"] / "compartir.jpg", p["nombre"], colores)
    (destino / "favicon.svg").write_text(D.favicon_svg(_DISENO), encoding="utf-8")
    huella = estilo + contenido + (str(Path(logo).stat().st_mtime) if _LOGO else "")
    _VERSION_RECURSOS = hashlib.md5(huella.encode("utf-8")).hexdigest()[:10]

    (destino / "estilo.css").write_text(estilo + "\n", encoding="utf-8")
    (destino / "sw.js").write_text(X.service_worker(_VERSION_RECURSOS) if _DISENO["instalable"] else X.SW_APAGADO,
                                   encoding="utf-8")
    (destino / ".nojekyll").write_text("", encoding="utf-8")
    # solo se publican en la web las rutas marcadas como «publicar»; el resto se gestionan en el panel
    rutas = _preparar_rutas([r for r in cargar_rutas(almacen.carpeta) if r.get("publicar")], visitados)
    (destino / "index.html").write_text(_indice(visitados, cfg, pendientes, rutas), encoding="utf-8")

    carpeta_pueblos = destino / "pueblos"
    carpeta_pueblos.mkdir(exist_ok=True)
    for i, p in enumerate(pueblos):
        avisar(f"Generando {p['nombre']}…")
        cp = carpeta_pueblos / p["slug"]
        validas = {f["archivo"] for f in p["fotos"]}
        for sub in ("fotos", "mini"):
            origen_dir = almacen.carpeta_pueblo(p["slug"]) / sub
            destino_dir = cp / sub
            for nombre in validas:
                o = origen_dir / nombre
                if o.exists():
                    _copiar_si_cambia(o, destino_dir / nombre)
            if destino_dir.exists():   # fotos quitadas del pueblo
                for f in destino_dir.iterdir():
                    if f.is_file() and f.name not in validas:
                        f.unlink()
        mismos = visitados if p.get("estado") != "pendiente" else pendientes
        j = mismos.index(p)
        anterior = mismos[j - 1] if j > 0 else None
        siguiente = mismos[j + 1] if j + 1 < len(mismos) else None
        cp.mkdir(parents=True, exist_ok=True)
        (cp / "index.html").write_text(_pagina_pueblo(p, anterior, siguiente, cfg), encoding="utf-8")

    # rutas míticas (si hay semilla): índice /rutas/ y una ficha por ruta
    carpeta_rutas = destino / "rutas"
    if rutas:
        carpeta_rutas.mkdir(exist_ok=True)
        (carpeta_rutas / "index.html").write_text(_pagina_rutas(rutas, cfg), encoding="utf-8")
        slugs_ruta = {r["slug"] for r in rutas}
        for r in rutas:
            cr = carpeta_rutas / r["slug"]
            cr.mkdir(parents=True, exist_ok=True)
            (cr / "index.html").write_text(_pagina_ruta(r, cfg), encoding="utf-8")
        for c in carpeta_rutas.iterdir():   # rutas quitadas de la semilla
            if c.is_dir() and c.name not in slugs_ruta and (c / "index.html").exists():
                shutil.rmtree(c)
    elif carpeta_rutas.exists():
        shutil.rmtree(carpeta_rutas)

    if _PREVIA:   # avisa a la vista previa abierta de que hay cambios
        import time as _t
        (destino / "_previa_v.js").write_text(f"window.__PREVIA_V={_t.time()!r};", encoding="utf-8")
    elif (destino / "_previa_v.js").exists():
        (destino / "_previa_v.js").unlink()
    # Pueblos borrados o despublicados: se quitan de la web (solo dentro de sitio/pueblos)
    publicados = {p["slug"] for p in pueblos}
    for c in carpeta_pueblos.iterdir():
        if c.is_dir() and c.name not in publicados and (c / "index.html").exists():
            shutil.rmtree(c)
    return len(pueblos)
