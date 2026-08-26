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

Toca exactamente 4 archivos:
    config/settings_data.json    identidad: paleta, tipografías, logo, favicon
    assets/nativa.css            tokens de marca (nuevo)
    snippets/stylesheets.liquid  engancha nativa.css
    templates/index.json         home reconstruida como funnel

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
   el editor). Aquí van los tokens propios y las decisiones
   editoriales que Horizon no expone como ajuste.
   ============================================================ */

:root {{
  --cacao:      {CACAO};
  --terracota:      {TERRA};      /* de trabajo: pasa AA sobre marfil */
  --terracota-marca:{TERRA_REF};  /* referencia de marca: solo formato grande */
  --arena:      {ARENA};
  --lino:       {LINO};
  --marfil:     {MARFIL};
  --sienna-logo:{SIENNA};   /* tinta del logotipo, NO es color de acción */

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
}}

/* Sin sombras: en paleta cálida ensucian el color. La profundidad
   viene del cambio de superficie marfil → lino → arena. */
:root {{ --color-shadow-rgb: 44 26 14; }}
.shadow, [class*='--shadow'] {{ box-shadow: none !important; }}

/* Medida de lectura. Renglones largos son la razón más común de que
   un sitio de belleza se lea amateur. */
.rte p, .prose p, .nativa-measure {{ max-width: var(--measure); }}

.button, button.button, a.button {{ letter-spacing: 0.02em; }}

/* Marcador de paso del ritual — dispositivo recurrente que hace que
   ROCÍO y AURA se lean como un sistema y no como dos productos. */
.nativa-step {{ display: flex; align-items: baseline; gap: var(--space-s);
  margin-block-end: var(--space-s); }}
.nativa-step__num {{ font-family: var(--font-h2--family, serif);
  font-size: var(--step-1); color: var(--terracota); line-height: 1; }}
.nativa-step__rule {{ flex: 1 1 auto; height: 1px; background: var(--terracota); opacity: .45; }}
.nativa-step__label {{ font-size: var(--step--1); letter-spacing: .12em;
  text-transform: uppercase; color: var(--text-secondary); }}

.nativa-muted {{ color: var(--text-secondary); font-size: var(--step--1); }}

/* Barra de envío gratis. Sin cuenta regresiva ni "quedan 3": la
   escasez del sitio son las 350 unidades reales del MOQ. */
.nativa-shipbar {{ background: var(--lino); color: var(--cacao);
  padding: var(--space-2xs) var(--space-s); font-size: var(--step--1); text-align: center; }}
.nativa-shipbar strong {{ color: var(--terracota); font-weight: 600; }}

/* Reseñas pendientes: vacías y marcadas a propósito. La FTC sanciona
   reseñas inventadas (16 CFR 465). */
.nativa-review-slot {{ border: 1px dashed var(--arena); padding: var(--space-m);
  color: var(--text-secondary); font-size: var(--step--1); text-align: center; }}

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

def _align(direction, halign, valign):
    """Horizon lee un par de ajustes distinto según la dirección del contenedor.

    En `row` usa horizontal_alignment / vertical_alignment.
    En `column` usa las variantes *_flex_direction_column.
    Se escriben los cuatro: solo se lee el par que corresponde.
    """
    return {"horizontal_alignment": halign, "vertical_alignment": valign,
            "horizontal_alignment_flex_direction_column": halign,
            "vertical_alignment_flex_direction_column": valign}


def GROUP(children, direction='column', gap=12, halign='flex-start', valign='flex-start',
          width=None, bg=None, pad=(0, 0)):
    s = {"content_direction": direction, "gap": gap,
         **_align(direction, halign, valign),
         "padding-block-start": pad[0], "padding-block-end": pad[1]}
    if width: s["width"] = width
    if bg:    s["background_color"] = bg
    return {"type": "group", "settings": s, "blocks": children}

def SECTION(children, gap=24, halign='center', pad=(48, 48), bg=None,
            direction='column', width='page-width'):
    s = {"content_direction": direction, "gap": gap,
         **_align(direction, halign, "center"),
         "section_width": width,
         "padding-block-start": pad[0], "padding-block-end": pad[1]}
    if bg: s["background_color"] = bg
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

    # 1 · Hero tipográfico. Sin foto a propósito: no hay fotografía real
    #     todavía, y un hero tipográfico en Cormorant se lee editorial
    #     mientras que un placeholder gris se lee roto.
    S["hero"] = SECTION(gap=20, halign='center', pad=(72, 56), bg=MARFIL, children=[
        T('<p>El Ritual NATIVA · 2 pasos</p>', 'h6', 'center', 'none', color=TERRA),
        T('<p>Luminosidad que se construye</p>', 'h1', 'center', 'normal'),
        T('<p>ROCÍO hidrata y prepara. AURA acompaña un tono más parejo y la defensa '
          'diaria frente al sol y la contaminación. Cinco minutos al día — el resto lo '
          'hace la constancia.</p>', 'paragraph', 'center', 'narrow'),
        T('<p><strong>El Ritual completo · ROCÍO 120 ml + AURA 50 ml</strong></p>',
          'paragraph', 'center', 'normal', color=CACAO),
        BTN('Quiero mi Ritual', 'shopify://products/el-ritual'),
        T('<p>Envío gratis · 30 días de garantía · Pago seguro</p>', 'h6', 'center', 'none'),
    ])

    # 2 · Escasez honesta: el MOQ real, no un contador falso.
    S["lote"] = SECTION(gap=8, halign='center', pad=(14, 14), bg=LINO, children=[
        T('<p>Primer lote limitado a 350 unidades</p>', 'h6', 'center', 'none', color=TERRA),
    ])

    # 3 · Beneficios, cada uno con su activo detrás.
    def beneficio(titulo, cuerpo, activos):
        return GROUP(width='33%', gap=8, children=[
            T(f'<p>{titulo}</p>', 'h4', 'left', 'none'),
            T(f'<p>{cuerpo}</p>', 'paragraph', 'left', 'none'),
            T(f'<p>{activos}</p>', 'h6', 'left', 'none', color=TERRA),
        ])

    S["beneficios"] = SECTION(gap=32, halign='center', pad=(64, 40), children=[
        T('<p>Tres cosas que vas a notar</p>', 'h2', 'center', 'normal'),
        T('<p>Cada beneficio tiene un activo detrás. Nada está por decoración.</p>',
          'paragraph', 'center', 'narrow'),
        GROUP(direction='row', gap=36, halign='center', valign='flex-start', children=[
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

    # 4 · Escalera de oferta, argumentada con la duración real del frasco.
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
        return GROUP(width='33%', gap=10, halign='center', pad=(28, 28),
                     bg=(LINO if destacado else None), children=kids)

    S["escalera"] = SECTION(gap=28, halign='center', pad=(56, 56), children=[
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

    # 5 · Cómo se usa. Incluye el aviso de que AURA no reemplaza SPF.
    def paso(n, titulo, cuerpo):
        return GROUP(width='33%', gap=8, children=[
            T(f'<p>Paso {n}</p>', 'h6', 'left', 'none', color=TERRA),
            T(f'<p>{titulo}</p>', 'h4', 'left', 'none'),
            T(f'<p>{cuerpo}</p>', 'paragraph', 'left', 'none'),
        ])

    S["ritual"] = SECTION(gap=32, halign='center', pad=(56, 56), bg=LINO, children=[
        T('<p>Cinco minutos</p>', 'h6', 'center', 'none', color=TERRA),
        T('<p>Tan simple que no se te olvida</p>', 'h2', 'center', 'normal'),
        GROUP(direction='row', gap=36, halign='center', valign='flex-start', children=[
            paso(1, 'ROCÍO sobre piel limpia',
                 'Dos o tres presiones con la piel aún húmeda. Absorbe en 30 segundos.'),
            paso(2, 'AURA, una o dos presiones',
                 'Presiona sobre rostro y cuello, sin frotar. Espera veinte segundos.'),
            paso(3, 'De día, protector solar',
                 'AURA no es protector solar. El SPF cierra el ritual y protege lo ganado.'),
        ]),
        BTN('Hacer el test de piel — 40 segundos', 'shopify://pages/test-de-piel', 'button-secondary'),
    ])

    # 6 · Reseñas vacías y marcadas. No se publican reseñas que no existen.
    def slot(txt):
        return GROUP(width='33%', gap=6, pad=(20, 20), halign='center', children=[
            T(f'<p>{txt}</p>', 'paragraph', 'center', 'none'),
        ])

    S["resenas"] = SECTION(gap=24, halign='center', pad=(56, 56), children=[
        T('<p>Primer Círculo</p>', 'h6', 'center', 'none', color=TERRA),
        T('<p>Probado antes de existir</p>', 'h2', 'center', 'normal'),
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

    # 7 · Garantía.
    S["garantia"] = SECTION(gap=18, halign='center', pad=(64, 64), bg=LINO, children=[
        T('<p>30 días</p>', 'h6', 'center', 'none', color=TERRA),
        T('<p>Si tu piel no se siente mejor, te devolvemos el dinero</p>', 'h2', 'center', 'narrow'),
        T('<p>Treinta días desde que recibes el pedido. Sin devolver el frasco a medias, '
          'sin preguntas incómodas. El riesgo lo asumimos nosotros, no tú.</p>',
          'paragraph', 'center', 'narrow'),
        BTN('Empezar sin riesgo', 'shopify://products/el-ritual'),
    ])

    # 8 · FAQ de objeciones.
    #     ENVÍOS: solo se promete envío local donde HAY bodega operando hoy —
    #     Australia y Colombia (esta última con dirección cargada y tarifa local
    #     en Shopify). España tiene dirección pero todavía no está como location
    #     en Shopify; Estados Unidos no tiene dirección. Prometer entrega local
    #     donde no hay stock es conducta engañosa ante la ACCC y la FTC.
    #     Cuando España y USA despachen de verdad, se agregan aquí.
    def fila(preg, resp):
        return {"type": "_accordion-row",
                "settings": {"heading": preg, "open_by_default": False},
                "blocks": [T(f'<p>{resp}</p>', 'paragraph', 'left', 'none')]}

    S["faq"] = SECTION(gap=24, halign='center', pad=(56, 56), children=[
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
            fila('¿Por qué solo 350 unidades?',
                 'No producimos de más para poder cuidar la fórmula. Cuando se agote, el siguiente lote '
                 'toma entre seis y ocho semanas.'),
         ]},
    ])

    # 9 · Cierre con el mismo CTA del hero.
    S["cierre"] = SECTION(gap=18, halign='center', pad=(72, 72), children=[
        T('<p>Los dos pasos · ROCÍO 120 ml + AURA 50 ml</p>', 'h6', 'center', 'none', color=TERRA),
        T('<p>Empieza tu ritual</p>', 'h2', 'center', 'normal'),
        BTN('Quiero mi Ritual', 'shopify://products/el-ritual'),
        T('<p>Envío gratis · 30 días de garantía · Pago seguro</p>', 'h6', 'center', 'none'),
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

def verificar_contraste(doc, verbose=True):
    fallos, revisados = [], 0

    def caminar(nodo, fondo, ruta):
        nonlocal revisados
        fondo = nodo.get('settings', {}).get('background_color') or fondo
        if nodo.get('type') == 'text':
            tinta = nodo['settings'].get('text_color') or CACAO
            if tinta.startswith('#'):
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
        if fallos:
            print(f"  {len(fallos)} POR DEBAJO de {UMBRAL_AA}:1 —")
            for ruta, t, f_, r in fallos:
                print(f"    {ruta}: {t} sobre {f_} = {r:.2f}:1")
        else:
            print(f"  todos >= {UMBRAL_AA}:1 (WCAG AA texto normal) OK")
    return fallos


# ═══════════════════════════════════════════════════════════════════════════
def main(root='.'):
    faltan = [d for d in ('config', 'assets', 'snippets', 'templates', 'blocks', 'sections')
              if not os.path.isdir(os.path.join(root, d))]
    if faltan:
        sys.exit(f"No parece un tema Horizon: faltan {faltan}")
    tocados = [aplicar_identidad(root), *aplicar_css(root), aplicar_home(root)]
    print("NATIVA aplicado sobre Horizon. Archivos escritos:")
    for t in tocados:
        print("  ", os.path.relpath(t, root))
    print()
    fallos = verificar_contraste(home())
    if fallos:
        sys.exit("Build detenido: hay texto por debajo del umbral de contraste.")

if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else '.')
