#!/usr/bin/env python3
"""
NATIVA · Constructor del tema Shopify
=====================================

Aplica toda la identidad y la home de NATIVA sobre una copia limpia del tema
Horizon oficial de Shopify. Es idempotente: se puede correr varias veces y
sobre una versión más nueva de Horizon sin romper nada.

Uso:
    git clone https://github.com/Shopify/horizon.git nativa-shopify-theme
    cd nativa-shopify-theme && rm -rf .git && git init -b main
    python3 build_nativa_theme.py .        # <- aplica NATIVA
    git add -A && git commit -m "NATIVA" && git push

Toca exactamente 6 archivos:
    config/settings_data.json    identidad: paleta, tipografías, logo, favicon
    assets/nativa.css            tokens de marca + movimiento (nuevo)
    snippets/stylesheets.liquid  engancha nativa.css
    templates/index.json         home reconstruida como funnel, con fotografía
    sections/header-group.json   barra de anuncio en español
    layout/theme.liquid          prerender de las fichas de producto

Las 9 fotos viven en Contenido -> Archivos de la tienda y se referencian
como shopify://shop_images/<archivo>.jpg. No van en el repo: si se
reemplaza un archivo por su versión definitiva desde el admin, la home
la toma sola sin tocar código.

    nativa-hero.jpg             nativa-textura.jpg
    nativa-circulo.jpg          nativa-calma.jpg
    nativa-frasco-rocio.jpg     nativa-frasco-aura.jpg
    nativa-caja-ritual.jpg      nativa-manos-rocio.jpg
    nativa-ventana-manana.jpg

Todo lo demás queda como Horizon de fábrica, para que el diff sea legible.
"""
import json, sys, os, re, collections

# ─── Paleta NATIVA ────────────────────────────────────────────────────────
CACAO   = "#2C1A0E"   # texto
# Terracota es el ÚNICO color de acción: botones, precio, enlaces.
# Se usa #A34E2E y no el #B85C38 de la guía de marca por contraste:
#   #B85C38  marfil 3.97 · lino 3.58  -> falla en las dos superficies
#   #A34E2E  marfil 4.98 · lino 4.49  -> falla sobre lino por una centesima
#   #9F4A2C  marfil 5.26 · lino 4.74  -> pasa en las dos, con margen
# Siete de los catorce usos de terracota caen sobre secciones de fondo
# lino (lote, ritual, garantia y la tarjeta destacada de la escalera),
# que es la superficie mas exigente. Se valida contra las dos.
# NATIVA usa terracota casi siempre a tamaños chicos (kickers de 12 px y
# etiquetas de botón de 16 px), justo donde 3.97:1 no alcanza. Es el
# oscurecimiento mínimo que pasa; a ojo sigue siendo la misma terracota.
# La guía de marca ya advertía "nunca pongas texto de párrafo en terracota".
TERRA     = "#9F4A2C"   # terracota de trabajo — pasa AA sobre marfil Y sobre lino
TERRA_REF = "#B85C38"   # terracota de referencia de marca — solo formato grande
ARENA   = "#D9C4A8"   # bordes suaves
LINO    = "#EDE3D5"   # superficie elevada
MARFIL  = "#F5EFE6"   # superficie de página
SIENNA  = "#834926"   # tinta medida en el logotipo — NO es color de acción

# ═══════════════════════════════════════════════════════════════════════════
# 1 · IDENTIDAD  →  config/settings_data.json
# ═══════════════════════════════════════════════════════════════════════════
IDENTIDAD = {
    "logo":              "shopify://shop_images/nativa-logo-horizontal.png",
    "logo_inverse":      "shopify://shop_images/nativa-logo-horizontal-claro.png",
    "logo_height":        34,
    "logo_height_mobile": 26,
    "favicon":           "shopify://shop_images/favicon-512.png",

    # Cormorant Garamond no existe en la biblioteca de Shopify.
    # Cormorant es la misma superfamilia, del mismo diseñador.
    "type_body_font":        "inter_n4",
    "type_subheading_font":  "inter_n5",
    "type_heading_font":     "cormorant_n3",
    "type_accent_font":      "inter_n5",
    "type_size_paragraph":   "16",
    "type_line_height_paragraph": "body-loose",

    "type_font_h1": "heading", "type_size_h1": "72",
    "type_line_height_h1": "display-tight", "type_letter_spacing_h1": "heading-tight",
    "type_case_h1": "none",
    "type_font_h2": "heading", "type_size_h2": "56",
    "type_line_height_h2": "display-tight", "type_letter_spacing_h2": "heading-tight",
    "type_case_h2": "none",
    "type_font_h3": "heading", "type_size_h3": "40",
    "type_line_height_h3": "display-normal", "type_letter_spacing_h3": "heading-tight",
    "type_case_h3": "none",
    "type_font_h4": "heading", "type_size_h4": "24", "type_line_height_h4": "display-tight",
    "type_font_h5": "subheading", "type_size_h5": "14", "type_line_height_h5": "display-loose",
    "type_font_h6": "subheading", "type_size_h6": "12", "type_line_height_h6": "display-loose",

    # Editorial: esquinas casi rectas, iconografía fina, sin sombras.
    "page_width": "normal",
    "icon_stroke": "thin",
    "badge_position": "top-left",
    "badge_corner_radius": 0,
    "badge_text_transform": "uppercase",
    "primary_button_border_width": 0,
    "button_border_radius_primary": 2,
    "secondary_button_border_width": 1,
    "button_border_radius_secondary": 2,
    "input_border_width": 1,
    "inputs_border_radius": 2,
    "popover_border_radius": 2,
    "product_corner_radius": 0,
    "card_corner_radius": 0,
    "variant_button_radius": 2,
    "variant_button_border_width": 1,
    "variant_swatch_radius": 32,          # el swatch es un punto, no una esquina

    "cart_type": "drawer",                # menos pasos hasta el checkout
    "show_add_discount_code": True,

    "color_palette": {
        "background": MARFIL, "foreground": CACAO,
        "color1": TERRA, "color2": LINO, "color3": ARENA,
    },

    # Horizon deriva el botón primario de `foreground` (cacao) por defecto.
    # Se reapunta a color1 (terracota) porque terracota es el color de acción:
    # un botón del mismo café que el texto deja de leerse como "comprá".
    "palette_primary_button_background": "{{ settings.color_palette.color1 }}",
    "palette_primary_button_text":       "{{ settings.color_palette.background }}",
    "palette_primary_button_border":     "{{ settings.color_palette.color1 }}",
    # Secundario: filete de arena sobre transparente, texto cacao.
    "palette_secondary_button_border":   "{{ settings.color_palette.color3 }}",
}

def aplicar_identidad(root):
    p = os.path.join(root, 'config/settings_data.json')
    src = open(p, encoding='utf-8').read()
    head = src[:src.index('{')]
    data = json.loads(src[src.index('{'):], object_pairs_hook=collections.OrderedDict)
    for bloque in (data["current"], data["presets"]["Default"]):
        bloque.update(IDENTIDAD)
    open(p, 'w', encoding='utf-8').write(head + json.dumps(data, indent=2, ensure_ascii=False) + "\n")
    return p

# ═══════════════════════════════════════════════════════════════════════════
# 2 · TOKENS  →  assets/nativa.css
# ═══════════════════════════════════════════════════════════════════════════
CSS = f"""/* ============================================================
   NATIVA — capa de marca sobre Horizon
   Los colores vivos salen de la paleta del tema (editables desde
   el editor). Aqui van los tokens propios, las decisiones
   editoriales que Horizon no expone como ajuste, y el movimiento.
   ============================================================ */

:root {{
  --cacao:      {CACAO};
  --terracota:      {TERRA};      /* de trabajo: pasa AA sobre marfil */
  --terracota-marca:{TERRA_REF};  /* referencia de marca: solo formato grande */
  --arena:      {ARENA};
  --lino:       {LINO};
  --marfil:     {MARFIL};
  --sienna-logo:{SIENNA};   /* tinta del logotipo, NO es color de accion */

  --text-secondary: #6B5344;

  --step--1: clamp(0.83rem, 0.8rem + 0.15vw, 0.9rem);
  --step-0:  clamp(1rem, 0.96rem + 0.2vw, 1.13rem);
  --step-1:  clamp(1.25rem, 1.15rem + 0.5vw, 1.5rem);
  --step-2:  clamp(1.6rem, 1.4rem + 1vw, 2.25rem);
  --step-3:  clamp(2rem, 1.6rem + 2vw, 3.5rem);
  --step-4:  clamp(2.5rem, 1.8rem + 3.5vw, 5.5rem);

  --space-2xs: 0.5rem;  --space-xs: 0.75rem;
  --space-s:   1rem;    --space-m:  1.5rem;
  --space-l:   2.5rem;  --space-xl: 4rem;
  --space-2xl: 6rem;    --space-3xl: 9rem;
  --measure: 68ch;

  --nativa-ease: cubic-bezier(0.22, 1, 0.36, 1);
}}

/* Sin sombras: en paleta calida ensucian el color. La profundidad
   viene del cambio de superficie marfil -> lino -> arena, y ahora
   tambien del cambio de superficie a fotografia. */
:root {{ --color-shadow-rgb: 44 26 14; }}
.shadow, [class*='--shadow'] {{ box-shadow: none !important; }}

/* Medida de lectura. Renglones largos son la razon mas comun de que
   un sitio de belleza se lea amateur. */
.rte p, .prose p, .nativa-measure {{ max-width: var(--measure); }}

.button, button.button, a.button {{ letter-spacing: 0.02em; }}

/* Marcador de paso del ritual — dispositivo recurrente que hace que
   ROCIO y AURA se lean como un sistema y no como dos productos. */
.nativa-step {{ display: flex; align-items: baseline; gap: var(--space-s);
  margin-block-end: var(--space-s); }}
.nativa-step__num {{ font-family: var(--font-h2--family, serif);
  font-size: var(--step-1); color: var(--terracota); line-height: 1; }}
.nativa-step__rule {{ flex: 1 1 auto; height: 1px; background: var(--terracota); opacity: .45; }}
.nativa-step__label {{ font-size: var(--step--1); letter-spacing: .12em;
  text-transform: uppercase; color: var(--text-secondary); }}

.nativa-muted {{ color: var(--text-secondary); font-size: var(--step--1); }}

/* Barra de envio gratis. Sin cuenta regresiva ni "quedan 3": la
   escasez del sitio son los 1.000 rituales reales del primer lote. */
.nativa-shipbar {{ background: var(--lino); color: var(--cacao);
  padding: var(--space-2xs) var(--space-s); font-size: var(--step--1); text-align: center; }}
.nativa-shipbar strong {{ color: var(--terracota); font-weight: 600; }}

/* Resenas pendientes: vacias y marcadas a proposito. La FTC sanciona
   resenas inventadas (16 CFR 465). */
.nativa-review-slot {{ border: 1px dashed var(--arena); padding: var(--space-m);
  color: var(--text-secondary); font-size: var(--step--1); text-align: center; }}

/* Contenido de página: <details> como acordeón legible.
   Horizon ya le pone cursor:pointer al <summary> pero le quita el
   marcador nativo, asi que en /pages/test-de-piel la persona veia tres
   frases sueltas y ninguna senal de que se abren. El signo hace el
   trabajo que hacia el triangulito. */
.page-content details, .rte details {{
  border-block-end: 1px solid var(--arena);
}}
.page-content details summary, .rte details summary {{
  gap: var(--space-s);
  padding-block: var(--space-s);
}}
.page-content details summary::-webkit-details-marker,
.rte details summary::-webkit-details-marker {{ display: none; }}
.page-content details summary::before, .rte details summary::before {{
  content: "+";
  color: var(--terracota);
  font-size: var(--step-1);
  line-height: 1;
  flex: 0 0 1ch;
}}
.page-content details[open] summary::before,
.rte details[open] summary::before {{ content: "–"; }}
.page-content details > *:not(summary),
.rte details > *:not(summary) {{
  padding-inline-start: calc(1ch + var(--space-s));
  padding-block-end: var(--space-s);
}}

/* ============================================================
   MOVIMIENTO
   Doctrina: el estado terminado es el que se escribe por defecto.
   Toda la animacion vive dentro de @supports + prefers-reduced-motion,
   asi que si el navegador no la entiende (Firefox hoy) o la persona
   pidio menos movimiento, la pagina queda completa y comprable.
   Cero JavaScript: animation-timeline corre en el hilo del compositor
   y no compite con los scripts de Shopify.
   ============================================================ */

/* Transicion entre paginas: una linea, sin framework, sin bundle.
   Los navegadores que no la soportan navegan normal. */
@view-transition {{ navigation: auto; }}

@keyframes nativa-reveal {{
  from {{ opacity: 0; transform: translateY(22px); }}
  to   {{ opacity: 1; transform: none; }}
}}

@supports (animation-timeline: view()) {{
  @media (prefers-reduced-motion: no-preference) {{

    /* Un reveal por bloque de primer nivel: marca el ritmo de lectura,
       no llama la atencion sobre si mismo. */
    .section-content-wrapper > * {{
      animation: nativa-reveal linear both;
      animation-timeline: view();
      animation-range: entry 8% entry 55%;
    }}

    /* OJO con el selector. En una plantilla JSON, Shopify NO usa la clave
       de la seccion como id: la prefija con el id del tema y queda
       id="shopify-section-template--21971235307657__hero". Escribir
       #shopify-section-hero no engancha nada y el movimiento se queda
       mudo sin que nada falle a la vista. Por eso se ancla al final del
       id con [id$="__hero"], que sobrevive a un cambio de tema. */

    /* El hero y la banda del lote NUNCA se animan: son lo primero que
       se pinta y el LCP es la metrica que mas pesa en la conversion. */
    [id$="__hero"] .section-content-wrapper > *,
    [id$="__lote"] .section-content-wrapper > * {{
      animation: none;
      opacity: 1;
      transform: none;
    }}

    /* Momento 3 de la doctrina: el orden ES el producto. ROCIO aparece
       y despues AURA, con el desfase escrito en el rango, no en un
       setTimeout. Se anima cada tarjeta y no el grupo que las contiene,
       para que las opacidades no se multipliquen. */
    [id$="__productos"] .section-content-wrapper > .group-block,
    [id$="__beneficios"] .section-content-wrapper > .group-block,
    [id$="__escalera"] .section-content-wrapper > .group-block,
    [id$="__ritual"] .section-content-wrapper > .group-block {{
      animation: none; opacity: 1; transform: none;
    }}
    [id$="__productos"] .layout-panel-flex--row > *,
    [id$="__beneficios"] .layout-panel-flex--row > *,
    [id$="__ritual"] .layout-panel-flex--row > *,
    [id$="__escalera"] .layout-panel-flex--row > * {{
      animation: nativa-reveal linear both;
      animation-timeline: view();
      animation-range: entry 8% entry 55%;
    }}
    [id$="__productos"] .layout-panel-flex--row > *:nth-child(2),
    [id$="__beneficios"] .layout-panel-flex--row > *:nth-child(2),
    [id$="__ritual"] .layout-panel-flex--row > *:nth-child(2),
    [id$="__escalera"] .layout-panel-flex--row > *:nth-child(2) {{
      animation-range: entry 14% entry 61%;
    }}
    [id$="__beneficios"] .layout-panel-flex--row > *:nth-child(3),
    [id$="__ritual"] .layout-panel-flex--row > *:nth-child(3),
    [id$="__escalera"] .layout-panel-flex--row > *:nth-child(3) {{
      animation-range: entry 20% entry 67%;
    }}
  }}
}}

/* Micro-interaccion: la foto respira al pasar el cursor. Solo transform,
   que no obliga al navegador a recalcular el layout. 320 ms, dentro del
   rango de micro-interaccion (200-400 ms). */
@media (prefers-reduced-motion: no-preference) and (hover: hover) {{
  .nativa-foto-viva {{ overflow: hidden; }}
  .nativa-foto-viva img {{ transition: transform 320ms var(--nativa-ease); }}
  .nativa-foto-viva:hover img {{ transform: scale(1.03); }}
}}

/* La foto nunca lleva esquina redondeada ni filete: el recorte es
   el borde. */
.image-block img {{ border-radius: 0; }}

@media (prefers-reduced-motion: reduce) {{
  *, *::before, *::after {{ animation-duration: .01ms !important; transition-duration: .01ms !important; }}
}}
"""

def aplicar_css(root):
    a = os.path.join(root, 'assets/nativa.css')
    open(a, 'w', encoding='utf-8').write(CSS)
    s = os.path.join(root, 'snippets/stylesheets.liquid')
    txt = open(s, encoding='utf-8').read()
    if 'nativa.css' not in txt:
        txt = txt.rstrip('\n') + "\n{{ 'nativa.css' | asset_url | stylesheet_tag }}\n"
        open(s, 'w', encoding='utf-8').write(txt)
    return a, s

# ═══════════════════════════════════════════════════════════════════════════
# 3 · HOME  →  templates/index.json
# ═══════════════════════════════════════════════════════════════════════════
def T(html, preset='rte', align='left', maxw='normal', width='100%', color=None, size=None):
    s = {"text": html, "type_preset": preset, "alignment": align, "max_width": maxw, "width": width}
    if color: s["text_color"] = color
    if size:  s["font_size"] = size
    return {"type": "text", "settings": s}

def BTN(label, link, style='button'):
    return {"type": "button", "settings": {"label": label, "link": link, "style_class": style}}

def IMG(fichero, ratio='portrait', width='fill', height='fit', pad=(0, 0, 0, 0), link=None):
    """Bloque de imagen de Horizon apuntando a un archivo de Contenido -> Archivos.

    `ratio` recorta: portrait = 4/5, landscape = 16/9, square = 1,
    adapt = la proporcion real del archivo. Horizon genera el srcset
    responsive solo, asi que el movil no descarga la version de 2560 px.
    """
    s = {"image": "shopify://shop_images/" + fichero,
         "image_ratio": ratio,
         "width": width, "custom_width": 100,
         "width_mobile": "fill", "custom_width_mobile": 100,
         "height": height,
         "border": "none", "border_radius": 0,
         "padding-block-start": pad[0], "padding-block-end": pad[1],
         "padding-inline-start": pad[2], "padding-inline-end": pad[3]}
    if link: s["link"] = link
    return {"type": "image", "settings": s}

def _align(direction, halign, valign):
    """Horizon lee un par de ajustes distinto segun la direccion del contenedor.

    En `row` usa horizontal_alignment / vertical_alignment.
    En `column` usa las variantes *_flex_direction_column.
    Se escriben los cuatro: solo se lee el par que corresponde.
    """
    return {"horizontal_alignment": halign, "vertical_alignment": valign,
            "horizontal_alignment_flex_direction_column": halign,
            "vertical_alignment_flex_direction_column": valign}


def _foto(s, imagen, overlay=None):
    """Pone una fotografia de fondo en una seccion o en un grupo.

    `overlay` es un hex de 8 digitos (con alfa). El velo no es decoracion:
    es lo unico que garantiza que el texto encima pase AA sobre CUALQUIER
    pixel de la foto. El autochequeo lo evalua contra blanco puro, que es
    el peor caso posible.
    """
    if not imagen:
        return s
    s["background_media"] = "image"
    s["background_image"] = "shopify://shop_images/" + imagen
    s["background_image_position"] = "cover"
    if overlay:
        s["toggle_overlay"] = True
        s["overlay_style"] = "solid"
        s["overlay_color"] = overlay
    return s


def GROUP(children, direction='column', gap=12, halign='flex-start', valign='flex-start',
          width=None, bg=None, pad=(0, 0), padx=(0, 0), foto=None, overlay=None, link=None):
    s = {"content_direction": direction, "gap": gap,
         **_align(direction, halign, valign),
         "vertical_on_mobile": True,
         "width_mobile": "fill", "custom_width_mobile": 100,
         "padding-block-start": pad[0], "padding-block-end": pad[1],
         "padding-inline-start": padx[0], "padding-inline-end": padx[1]}
    if width: s["width"] = width
    if bg:    s["background_color"] = bg
    if link:  s["link"] = link
    _foto(s, foto, overlay)
    return {"type": "group", "settings": s, "blocks": children}

def SECTION(children, gap=24, halign='center', pad=(48, 48), bg=None,
            direction='column', width='page-width', foto=None, overlay=None,
            alto='', valign='center'):
    s = {"content_direction": direction, "gap": gap,
         **_align(direction, halign, valign),
         "vertical_on_mobile": True,
         "section_width": width,
         "section_height": alto,
         "padding-block-start": pad[0], "padding-block-end": pad[1]}
    if bg: s["background_color"] = bg
    _foto(s, foto, overlay)
    return {"type": "section", "settings": s, "blocks": children}

def _num(blocks):
    """Convierte listas en el par (dict de bloques, orden) que espera Shopify.

    CRÍTICO: Shopify NO renderiza un bloque que no esté listado en el
    `block_order` de su padre. Sin esto las secciones salen como bandas de
    color vacías: los ajustes de la sección se aplican, el contenido no.
    """
    out = collections.OrderedDict()
    orden = []
    for i, b in enumerate(blocks):
        b = dict(b)
        hijos = b.get('blocks')
        if hijos:
            b['blocks'], b['block_order'] = _num(hijos)
        else:
            b['blocks'] = {}
        clave = f"b{i}_{b['type'].strip('_').replace('-', '_')}"
        out[clave] = b
        orden.append(clave)
    return out, orden

def home():
    S = collections.OrderedDict()

    # ── Fotografia disponible ──────────────────────────────────────────────
    # Son renders de produccion, no fotografia de muestra fisica todavia.
    # REGLA: solo se usan encuadres donde la etiqueta del frasco NO es
    # legible al tamano en que se muestran. Los renders limpios de estudio
    # dicen "Hydrating Milk Toner" y "Environmental Defense Serum 30 ml",
    # nombres y tamano viejos, y ninguno de esos entra a la tienda.
    #
    # Los cinco archivos que muestran un frasco de cerca estan RETOCADOS:
    # se les borro el descriptor viejo del render. Al tamano en que la home
    # los muestra ese texto SI se lee, y decia cosas que hoy son falsas:
    #   'HYDRATING MILK TONIC'  ->  ROCIO es un tonico lacteo, y en espanol
    #   '100 ml' en AURA        ->  la spec confirmada es 50 ml
    # El frasco queda con NATIVA · RITUALES DE NUESTRA TIERRA · nombre, que
    # es lo unico que hoy es cierto. Llevan nombre propio para no pisar los
    # originales sin retocar, que siguen en Archivos hasta que se borren.
    HERO     = "nativa-hero.jpg"            # rostro, luz calida — sin producto
    TEXTURA  = "nativa-textura.jpg"         # piel y cabello, gota
    CIRCULO  = "nativa-circulo.jpg"         # dos mujeres — Primer Circulo
    CALMA    = "nativa-calma.jpg"           # rostro en penumbra calida
    ROCIO_F  = "nativa-frasco-rocio.jpg"    # RETOCADA
    AURA_F   = "nativa-frasco-aura.jpg"     # RETOCADA
    RITUAL_F = "nativa-caja-ritual.jpg"     # RETOCADA
    MANOS    = "nativa-manos-rocio.jpg"     # RETOCADA
    VENTANA  = "nativa-ventana-manana.jpg"  # RETOCADA

    # Velo sobre fotografia: 70% de cacao. No es estetica, es el unico
    # modo de garantizar AA sobre CUALQUIER pixel. El autochequeo lo mide
    # contra blanco puro (el peor caso) y da 5.47:1 con marfil encima.
    VELO = "#2C1A0EB3"

    # 1 · Hero partido: fotografia a la izquierda, argumento a la derecha.
    #     La foto va primera en el DOM para que en movil sea lo primero que
    #     se ve — era exactamente la queja: una pared de texto sobre crema.
    #     No lleva reveal: es el LCP y cada 100 ms cuestan ~3.5% de conversion.
    S["hero"] = SECTION(direction='row', gap=44, halign='center', valign='center',
                        pad=(0, 0), bg=MARFIL, children=[
        IMG(HERO, ratio='portrait', width='46%'),
        GROUP(width='54%', gap=18, halign='flex-start', valign='center',
              pad=(40, 40), children=[
            T('<p>El Ritual NATIVA · 2 pasos</p>', 'h6', 'left', 'none', color=TERRA),
            T('<p>Luminosidad que se construye</p>', 'h1', 'left', 'normal'),
            T('<p>ROCÍO hidrata y prepara. AURA acompaña un tono más parejo y la defensa '
              'diaria frente al sol y la contaminación. Cinco minutos al día — el resto lo '
              'hace la constancia.</p>', 'paragraph', 'left', 'normal'),
            T('<p><strong>El Ritual completo · ROCÍO 120 ml + AURA 50 ml</strong></p>',
              'paragraph', 'left', 'normal', color=CACAO),
            BTN('Quiero mi Ritual', 'shopify://products/el-ritual'),
            T('<p>Envío gratis · 30 días de garantía · Pago seguro</p>', 'h6', 'left', 'none'),
        ]),
    ])

    # 2 · Escasez honesta: el lote real, no un contador falso.
    #     LA CIFRA: 1.000 rituales = 500 por bodega = 1.000 ROCÍO + 1.000 AURA
    #     = 2.000 frascos. Se dice "rituales" y no "unidades" a propósito:
    #     un ritual son dos frascos, y "1.000 unidades" se leía como 1.000
    #     frascos, que es la mitad. Coincide exactamente con el inventario
    #     cargado en Shopify (400 sets + 100 + 100 por bodega).
    #     ORIGEN: decisión de Diego, 26/08/2026. NO sale de los documentos:
    #     Planeación y Metas §7.3 presupuesta 500 u de ROCÍO y deja el batch
    #     de AURA como "pendiente — requiere cotización 100 ml", y Resumen de
    #     Negocio §10 fija el MOQ objetivo en 350–500 u. Si la orden de compra
    #     final sale distinta, ESTA LÍNEA Y EL FAQ SE CORRIGEN ANTES DE ABRIR
    #     LA TIENDA: es una afirmación de escasez pública.
    S["lote"] = SECTION(gap=8, halign='center', pad=(14, 14), bg=LINO, children=[
        T('<p>Primer lote limitado a 1.000 rituales</p>', 'h6', 'center', 'none', color=TERRA),
    ])

    # 3 · Los dos pasos, con cara. Antes la home nunca mostraba el producto:
    #     se pedia comprar un frasco que la persona no habia visto nunca.
    def tarjeta(foto, nombre, descriptor, cuerpo, handle):
        return GROUP(width='50%', gap=12, halign='flex-start', children=[
            IMG(foto, ratio='portrait', width='fill'),
            T(f'<p>{nombre}</p>', 'h3', 'left', 'none'),
            T(f'<p>{descriptor}</p>', 'h6', 'left', 'none', color=TERRA),
            T(f'<p>{cuerpo}</p>', 'paragraph', 'left', 'none'),
            BTN(f'Ver {nombre}', f'shopify://products/{handle}', 'button-secondary'),
        ])

    S["productos"] = SECTION(gap=36, halign='center', pad=(72, 64), children=[
        T('<p>Los dos pasos</p>', 'h6', 'center', 'none', color=TERRA),
        T('<p>Uno prepara. El otro protege.</p>', 'h2', 'center', 'normal'),
        GROUP(direction='row', gap=40, halign='center', valign='flex-start', children=[
            tarjeta(ROCIO_F, 'ROCÍO', 'Tónico lácteo hidratante · 120 ml',
                    'Agua de arroz fermentada como base. Textura lechosa que absorbe en '
                    '30 segundos y deja la piel lista, sin sensación pegajosa.', 'rocio'),
            tarjeta(AURA_F, 'AURA', 'Sérum de luminosidad y defensa diaria · 50 ml',
                    'Ácido tranexámico, alfa arbutina, niacinamida y ectoína, en envase '
                    'airless que protege los activos de la luz.', 'aura'),
        ]),
    ])

    # 4 · Beneficios. Fotografia de textura al lado, porque un beneficio de
    #     piel se argumenta con piel, no con una viñeta.
    def beneficio(titulo, cuerpo, activos):
        return GROUP(gap=6, children=[
            T(f'<p>{titulo}</p>', 'h4', 'left', 'none'),
            T(f'<p>{cuerpo}</p>', 'paragraph', 'left', 'none'),
            T(f'<p>{activos}</p>', 'h6', 'left', 'none', color=TERRA),
        ])

    S["beneficios"] = SECTION(gap=44, halign='center', pad=(72, 72), bg=LINO,
                              direction='row', valign='center', children=[
        IMG(TEXTURA, ratio='portrait', width='40%'),
        GROUP(width='60%', gap=28, halign='flex-start', valign='center', children=[
            T('<p>Tres cosas que vas a notar</p>', 'h2', 'left', 'normal'),
            beneficio('Un tono más parejo',
                      'La piel se ve más uniforme y las manchas se notan menos con el uso diario.',
                      'Ácido tranexámico, alfa arbutina y niacinamida'),
            beneficio('Hidratación que dura',
                      'Nada de piel tirante a media tarde. Textura lechosa que absorbe en 30 segundos.',
                      'Agua de arroz, ceramidas, centella y beta-glucano'),
            beneficio('Defensa todos los días',
                      'Sol fuerte, contaminación, aire acondicionado. La piel aguanta mejor el día.',
                      'Ectoína en AURA, el paso de defensa'),
        ]),
    ])

    # 5 · Escalera de oferta, argumentada con la duracion real del frasco.
    def plan(etiqueta, meses, subtitulo, contenido, extra, cta, destacado=False):
        kids = []
        if etiqueta:
            kids.append(T(f'<p>{etiqueta}</p>', 'h6', 'center', 'none', color=TERRA))
        kids += [
            T(f'<p>{meses}</p>', 'h3', 'center', 'none'),
            T(f'<p>{subtitulo}</p>', 'h6', 'center', 'none'),
            T(f'<p>{contenido}</p>', 'paragraph', 'center', 'none'),
            T(f'<p>{extra}</p>', 'h6', 'center', 'none'),
            BTN(cta, 'shopify://products/el-ritual', 'button' if destacado else 'button-secondary'),
        ]
        return GROUP(width='33%', gap=10, halign='center', pad=(28, 28), padx=(20, 20),
                     bg=(LINO if destacado else None), children=kids)

    S["escalera"] = SECTION(gap=28, halign='center', pad=(72, 72), children=[
        T('<p>Elige tu ritual</p>', 'h2', 'center', 'normal'),
        T('<p>Cada frasco dura entre 7 y 8 semanas con uso diario. Por eso el ritual de '
          '3 meses sale mejor: es el tiempo que la piel necesita para mostrar cambios de tono.</p>',
          'paragraph', 'center', 'narrow'),
        GROUP(direction='row', gap=24, halign='center', valign='flex-start', children=[
            plan('', '1 mes', 'Probar el ritual', 'ROCÍO 120 ml + AURA 50 ml', 'Envío gratis', 'Añadir'),
            plan('Más elegido', '3 meses', 'El ritual completo', '3 × ROCÍO + 3 × AURA',
                 'Envío gratis + garantía de 30 días', 'Quiero este', destacado=True),
            plan('Equilibrado', '2 meses', 'Entrar en rutina', '2 × ROCÍO + 2 × AURA',
                 'Envío gratis', 'Añadir'),
        ]),
        T('<p>¿Prefieres empezar con un solo producto? '
          '<a href="/collections/all">Ver ROCÍO y AURA por separado</a></p>',
          'paragraph', 'center', 'normal'),
    ])

    # 6 · Como se usa. Incluye el aviso de que AURA no reemplaza SPF.
    def paso(n, titulo, cuerpo):
        return GROUP(gap=6, children=[
            T(f'<p>Paso {n}</p>', 'h6', 'left', 'none', color=TERRA),
            T(f'<p>{titulo}</p>', 'h4', 'left', 'none'),
            T(f'<p>{cuerpo}</p>', 'paragraph', 'left', 'none'),
        ])

    S["ritual"] = SECTION(gap=44, halign='center', pad=(72, 72), direction='row',
                          valign='center', children=[
        GROUP(width='55%', gap=24, halign='flex-start', valign='center', children=[
            T('<p>Cinco minutos</p>', 'h6', 'left', 'none', color=TERRA),
            T('<p>Tan simple que no se te olvida</p>', 'h2', 'left', 'normal'),
            paso(1, 'ROCÍO sobre piel limpia',
                 'Dos o tres presiones con la piel aún húmeda. Absorbe en 30 segundos.'),
            paso(2, 'AURA, una o dos presiones',
                 'Presiona sobre rostro y cuello, sin frotar. Espera veinte segundos.'),
            paso(3, 'De día, protector solar',
                 'AURA no es protector solar. El SPF cierra el ritual y protege lo ganado.'),
            BTN('Hacer el test de piel — 40 segundos', 'shopify://pages/test-de-piel', 'button-secondary'),
        ]),
        IMG(MANOS, ratio='portrait', width='45%'),
    ])

    # 7 · Banda a sangre. Es la unica seccion sin nada que hacer: la marca
    #     vende cinco minutos de calma y la pagina tiene que dejar respirar
    #     al menos una vez. Sin boton a proposito.
    S["calma"] = SECTION(width='full-width', foto=CALMA, overlay=VELO, alto='medium',
                         gap=14, halign='center', pad=(120, 120), children=[
        T('<p>Ciencia con alma</p>', 'h6', 'center', 'none', color=MARFIL),
        T('<p>Veinte segundos de silencio</p>', 'h2', 'center', 'normal', color=MARFIL),
        T('<p>Después de AURA, antes del protector solar. Ese silencio no es relleno: '
          'es el momento en que el ritual deja de ser una tarea.</p>',
          'paragraph', 'center', 'narrow', color=MARFIL),
    ])

    # 8 · Resenas vacias y marcadas. No se publican resenas que no existen.
    def slot(txt):
        return GROUP(width='33%', gap=6, pad=(20, 20), padx=(16, 16), halign='center', children=[
            T(f'<p>{txt}</p>', 'paragraph', 'center', 'none'),
        ])

    S["resenas"] = SECTION(gap=28, halign='center', pad=(72, 72), children=[
        T('<p>Primer Círculo</p>', 'h6', 'center', 'none', color=TERRA),
        T('<p>Probado antes de existir</p>', 'h2', 'center', 'normal'),
        IMG(CIRCULO, ratio='landscape', width='100%'),
        T('<p>Antes de elegir fórmula, un grupo de mujeres evaluó las propuestas de varios '
          'laboratorios: textura, absorción, aroma y cómo se sentía la piel.</p>',
          'paragraph', 'center', 'narrow'),
        GROUP(direction='row', gap=20, halign='center', valign='flex-start', children=[
            slot('[Reseña real pendiente — se llena con las primeras clientas después del lanzamiento]'),
            slot('[Reseña real pendiente — con foto de la clienta]'),
            slot('[Reseña real pendiente — objetivo: 5 reseñas por producto antes de pautar]'),
        ]),
        T('<p>Estos espacios están vacíos a propósito: no publicamos reseñas que no existan. '
          'Se llenan con las primeras compradoras reales.</p>', 'h6', 'center', 'narrow'),
    ])

    # 9 · Garantia. Al lado, la caja abriendose: la garantia se juega en ese
    #     momento exacto, no en un parrafo.
    S["garantia"] = SECTION(gap=44, halign='center', pad=(64, 64), bg=LINO,
                            direction='row', valign='center', children=[
        GROUP(width='56%', gap=16, halign='flex-start', valign='center', children=[
            T('<p>30 días</p>', 'h6', 'left', 'none', color=TERRA),
            T('<p>Si tu piel no se siente mejor, te devolvemos el dinero</p>',
              'h2', 'left', 'normal'),
            T('<p>Treinta días desde que recibes el pedido. Sin devolver el frasco a medias, '
              'sin preguntas incómodas. El riesgo lo asumimos nosotros, no tú.</p>',
              'paragraph', 'left', 'normal'),
            BTN('Empezar sin riesgo', 'shopify://products/el-ritual'),
        ]),
        IMG(RITUAL_F, ratio='portrait', width='40%'),
    ])

    # 10 · FAQ de objeciones.
    #     ENVIOS: solo se promete envio local donde HAY bodega operando hoy —
    #     Australia y Colombia (esta ultima con direccion cargada y tarifa local
    #     en Shopify). Espana tiene direccion pero todavia no esta como location
    #     en Shopify; Estados Unidos no tiene direccion. Prometer entrega local
    #     donde no hay stock es conducta enganosa ante la ACCC y la FTC.
    #     Cuando Espana y USA despachen de verdad, se agregan aqui.
    def fila(preg, resp):
        return {"type": "_accordion-row",
                "settings": {"heading": preg, "open_by_default": False},
                "blocks": [T(f'<p>{resp}</p>', 'paragraph', 'left', 'none')]}

    S["faq"] = SECTION(gap=24, halign='center', pad=(64, 64), children=[
        T('<p>Antes de que preguntes</p>', 'h2', 'center', 'normal'),
        {"type": "accordion", "settings": {"icon": "plus", "dividers": True, "type_preset": "h5"},
         "blocks": [
            fila('¿En cuánto tiempo se ve algo?',
                 'La hidratación y el confort se sienten desde los primeros días. Los cambios de tono '
                 'son otra historia: la piel se renueva por ciclos, y por eso el ritual de 3 meses es '
                 'el que tiene sentido si lo que buscas es tono.'),
            fila('¿Sirve para piel sensible?',
                 'Sí. Las dos fórmulas evitan fragancias intensas y usan activos tolerados por piel '
                 'sensible: pantenol, beta-glucano, ceramidas y alfa arbutina.'),
            fila('¿Puedo comprar solo uno?',
                 'Puedes. Pero funcionan como sistema: ROCÍO prepara la piel para que AURA se '
                 'distribuya mejor y se sienta más cómodo. Comprándolos juntos ahorras.'),
            fila('¿A dónde envían?',
                 'Hoy despachamos desde bodega propia en Australia y Colombia: en esos dos países el '
                 'envío es nacional, llega en 3 a 5 días hábiles y cuesta lo que cuesta un envío local, '
                 'no uno internacional. Al resto del mundo, España y Estados Unidos incluidos, enviamos '
                 'desde Australia. El precio se muestra en tu moneda y el costo exacto del envío aparece '
                 'en el checkout antes de que pagues, siempre.'),
            fila('¿Reemplaza al protector solar?',
                 'No, y desconfía de quien te diga lo contrario. AURA acompaña la luminosidad y la '
                 'defensa frente al estrés ambiental, pero el SPF es un producto aparte y no negociable.'),
            fila('¿Por qué solo 1.000 rituales?',
                 'El primer lote son 500 rituales en Australia y 500 en Colombia. No producimos de más '
                 'para poder cuidar la fórmula. Cuando se agote, el siguiente lote toma entre seis y '
                 'ocho semanas.'),
            fila('¿Las fotos son del producto real?',
                 'Las imágenes que ves son renders de producción hechos con el arte final del envase. '
                 'La fotografía del frasco físico se publica en cuanto lleguen las muestras de '
                 'preproducción, y esta respuesta desaparece de aquí ese mismo día.'),
         ]},
    ])

    # 11 · Cierre con el mismo CTA del hero, en espejo del hero: aqui el
    #      texto va primero y la foto despues, para que en movil el boton
    #      quede arriba y no debajo de una imagen alta.
    S["cierre"] = SECTION(direction='row', gap=44, halign='center', valign='center',
                          pad=(0, 0), children=[
        GROUP(width='52%', gap=18, halign='flex-start', valign='center',
              pad=(48, 48), children=[
            T('<p>Los dos pasos · ROCÍO 120 ml + AURA 50 ml</p>', 'h6', 'left', 'none', color=TERRA),
            T('<p>Empieza tu ritual</p>', 'h2', 'left', 'normal'),
            T('<p>Un lote de 1.000 rituales, dos bodegas propias y treinta días para '
              'cambiar de opinión.</p>', 'paragraph', 'left', 'normal'),
            BTN('Quiero mi Ritual', 'shopify://products/el-ritual'),
            T('<p>Envío gratis · 30 días de garantía · Pago seguro</p>', 'h6', 'left', 'none'),
        ]),
        IMG(VENTANA, ratio='portrait', width='48%'),
    ])

    secciones = collections.OrderedDict()
    for k, sec in S.items():
        sec = dict(sec)
        sec['blocks'], sec['block_order'] = _num(sec['blocks'])
        secciones[k] = sec
    return {"sections": secciones, "order": list(S.keys())}


def aplicar_home(root):
    p = os.path.join(root, 'templates/index.json')
    head = open(p, encoding='utf-8').read()
    head = head[:head.index('{')]
    open(p, 'w', encoding='utf-8').write(head + json.dumps(home(), indent=2, ensure_ascii=False) + "\n")
    return p


# ═══════════════════════════════════════════════════════════════════════════
# 4 · AUTOCHEQUEO DE CONTRASTE
#     Se corre en cada build. Recorre la home resolviendo, para cada nodo de
#     texto, el fondo que hereda de su ancestro mas cercano — no el fondo de
#     pagina. Ese fue el bug: terracota pasaba sobre marfil y fallaba sobre
#     lino, y mirar solo el fondo de pagina no lo mostraba.
# ═══════════════════════════════════════════════════════════════════════════
UMBRAL_AA = 4.5   # WCAG 2.1 AA, texto normal

def _lum(hexcolor):
    c = hexcolor.lstrip('#')
    r, g, b = (int(c[i:i+2], 16) / 255 for i in (0, 2, 4))
    f = lambda v: v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4
    return 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(b)

def _ratio(a, b):
    hi, lo = sorted((_lum(a), _lum(b)), reverse=True)
    return (hi + 0.05) / (lo + 0.05)

def _sobre_blanco(hex8):
    """Peor caso de un velo sobre fotografia: el velo compuesto sobre blanco puro.

    No sabemos que pixel tiene la foto debajo del texto, y va a cambiar el dia
    que se reemplace el archivo. Lo unico que se puede garantizar es el limite:
    si el texto pasa AA contra el velo sobre blanco, pasa contra cualquier foto.
    """
    c = hex8.lstrip('#')
    r, g, b = (int(c[i:i+2], 16) for i in (0, 2, 4))
    a = int(c[6:8], 16) / 255 if len(c) >= 8 else 1.0
    mezcla = lambda canal: round(canal * a + 255 * (1 - a))
    return '#%02X%02X%02X' % (mezcla(r), mezcla(g), mezcla(b))


SIN_VELO = 'FOTO-SIN-VELO'

def verificar_contraste(doc, verbose=True):
    fallos, revisados, fotos = [], 0, 0

    def caminar(nodo, fondo, ruta):
        nonlocal revisados, fotos
        st = nodo.get('settings', {})
        if st.get('background_media') == 'image':
            fotos += 1
            velo = st.get('overlay_color') if st.get('toggle_overlay') else None
            fondo = _sobre_blanco(velo) if velo else SIN_VELO
        elif st.get('background_color'):
            fondo = st['background_color']
        if nodo.get('type') == 'text':
            tinta = st.get('text_color') or CACAO
            if fondo == SIN_VELO:
                revisados += 1
                fallos.append((ruta, tinta, 'fotografia sin velo', 0.0))
            elif tinta.startswith('#'):
                revisados += 1
                r = _ratio(tinta, fondo)
                if r < UMBRAL_AA:
                    fallos.append((ruta, tinta, fondo, r))
        for k in nodo.get('block_order', []):
            caminar(nodo['blocks'][k], fondo, f"{ruta}/{k}")

    for nombre in doc['order']:
        caminar(doc['sections'][nombre], MARFIL, nombre)

    if verbose:
        print(f"Contraste: {revisados} nodos de texto revisados contra su fondo heredado.")
        if fotos:
            print(f"  {fotos} superficie(s) fotografica(s): medidas contra el velo sobre blanco puro,")
            print(f"  que es el pixel mas claro que la foto podria tener debajo del texto.")
        if fallos:
            print(f"  {len(fallos)} POR DEBAJO de {UMBRAL_AA}:1 —")
            for ruta, t, f_, r in fallos:
                if f_ == 'fotografia sin velo':
                    print(f"    {ruta}: {t} sobre foto sin velo — imposible de garantizar")
                else:
                    print(f"    {ruta}: {t} sobre {f_} = {r:.2f}:1")
        else:
            print(f"  todos >= {UMBRAL_AA}:1 (WCAG AA texto normal) OK")
    return fallos


# ═══════════════════════════════════════════════════════════════════════════
# 5 · BARRA DE ANUNCIO  →  sections/header-group.json
#     Dos mensajes que rotan. Los dos son verdad en LOS CUATRO mercados:
#     el umbral de envío gratis está puesto por debajo del precio de El
#     Ritual en AUD, COP, EUR y USD, así que "envío gratis en El Ritual"
#     no es una promesa que se rompa al cambiar de moneda. Por eso no
#     lleva cifra: una cifra en dólares australianos es falsa en Bogotá.
# ═══════════════════════════════════════════════════════════════════════════
ANUNCIOS = [
    "Envío gratis en El Ritual · 30 días de garantía",
    "Primer lote limitado a 1.000 rituales",
]

def aplicar_encabezado(root):
    p = os.path.join(root, 'sections/header-group.json')
    src = open(p, encoding='utf-8').read()
    head = src[:src.index('{')]
    data = json.loads(src[src.index('{'):], object_pairs_hook=collections.OrderedDict)

    for clave, sec in data.get('sections', {}).items():
        if sec.get('type') != 'header-announcements':
            continue
        modelo = next(iter(sec['blocks'].values()), None)
        base = dict(modelo['settings']) if modelo else {
            "link": "", "font": "var(--font-subheading--family)",
            "font_size": "0.75rem", "weight": "", "letter_spacing": "normal",
            "case": "none"}
        bloques, orden = collections.OrderedDict(), []
        for i, texto in enumerate(ANUNCIOS):
            k = f"anuncio_nativa_{i}"
            bloques[k] = {"type": "_announcement",
                          "settings": {**base, "text": texto},
                          "blocks": {}}
            orden.append(k)
        sec['blocks'], sec['block_order'] = bloques, orden

    open(p, 'w', encoding='utf-8').write(head + json.dumps(data, indent=2, ensure_ascii=False) + "\n")
    return p


# ═══════════════════════════════════════════════════════════════════════════
# 6 · PRERENDER  →  layout/theme.liquid
#     Vale mas que cualquier efecto visual de esta lista: el navegador deja
#     lista la ficha de producto antes de que la persona haga clic, y la
#     transicion ocurre entre dos documentos ya pintados. Ray-Ban midio el
#     doble de conversion en movil aplicando prerender a paginas clave.
#     `moderate` y no `eager` a proposito: con catalogo grande, eager gasta
#     los datos de la persona. NATIVA tiene tres productos, cabe entero.
# ═══════════════════════════════════════════════════════════════════════════
PRERENDER = """
  {%- comment -%} NATIVA: prerender de las fichas de producto {%- endcomment -%}
  <script type="speculationrules">
    {"prerender":[{"where":{"href_matches":"/products/*"},"eagerness":"moderate"}]}
  </script>
"""

def aplicar_layout(root):
    p = os.path.join(root, 'layout/theme.liquid')
    txt = open(p, encoding='utf-8').read()
    if 'speculationrules' not in txt:
        txt = txt.replace('</head>', PRERENDER + '  </head>', 1)
        open(p, 'w', encoding='utf-8').write(txt)
    return p


# ═══════════════════════════════════════════════════════════════════════════
def main(root='.'):
    faltan = [d for d in ('config', 'assets', 'snippets', 'templates', 'blocks', 'sections')
              if not os.path.isdir(os.path.join(root, d))]
    if faltan:
        sys.exit(f"No parece un tema Horizon: faltan {faltan}")
    tocados = [aplicar_identidad(root), *aplicar_css(root),
               aplicar_home(root), aplicar_encabezado(root), aplicar_layout(root)]
    print("NATIVA aplicado sobre Horizon. Archivos escritos:")
    for t in tocados:
        print("  ", os.path.relpath(t, root))
    print()
    fallos = verificar_contraste(home())
    if fallos:
        sys.exit("Build detenido: hay texto por debajo del umbral de contraste.")

if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else '.')
