#!/usr/bin/env python3
"""
NATIVA · Tienda V2 · constructor de la home
==========================================

Escribe `templates/index.json` componiendo presets reales de Horizon y los
bloques propios de `blocks/nativa-*.liquid`. También deja la barra de anuncio y
el pie en español. No toca ningún archivo de Horizon.

Uso, desde la raíz del tema:
    python3 tools/build_home.py

Antes de escribir, valida cada ajuste contra los `{% schema %}` reales del tema
(Shopify descarta en silencio una plantilla inválida y la home responde 404) y
el contraste AA de cada texto contra el fondo que hereda. Si algo falla, aborta.

La home es un archivo de datos: una vez subida, Diego la edita desde el editor
visual y ese editor escribe sus cambios de vuelta al repo. Este script existe
para construirla bien la primera vez y para reconstruirla si hace falta.
"""
import json, sys, os, re, collections

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# ─── Paleta (contraste medido en la V1) ───────────────────────────────────
CACAO = "#2C1A0E"; TERRA = "#9F4A2C"; ARENA = "#D9C4A8"; LINO = "#EDE3D5"; MARFIL = "#F5EFE6"
VELO = "#2C1A0EB3"   # 70 % de cacao sobre foto; marfil encima pasa AA en el peor caso

IMG_BASE = "shopify://shop_images/"
HERO = "nativa-hero.jpg"; TEXTURA = "nativa-textura.jpg"; MANOS = "nativa-manos-rocio.jpg"
CALMA = "nativa-calma.jpg"; CIRCULO = "nativa-circulo.jpg"; VENTANA = "nativa-ventana-luz.jpg"

# ═══ Ayudantes de bloques ═════════════════════════════════════════════════
def T(html, preset='rte', align='left', maxw='normal', width='fit-content', color=None, size=None):
    s = {"text": html, "type_preset": preset, "alignment": align, "max_width": maxw, "width": width}
    if color: s["text_color"] = color
    if size:  s["font_size"] = size
    return {"type": "text", "settings": s}

def BTN(label, link, style='button'):
    return {"type": "button", "settings": {"label": label, "link": link, "style_class": style}}

def _ancho(v, sufijo=''):
    k, kc = 'width' + sufijo, 'custom_width' + sufijo
    if v is None: return {}
    if isinstance(v, str) and v.endswith('%'): v = float(v[:-1])
    if isinstance(v, (int, float)): return {k: 'custom', kc: max(0, min(100, round(v)))}
    return {k: v, kc: 100}

def _align(direction, halign, valign):
    # space-between solo existe en la variante de fila; la de columna no lo admite.
    hcol = 'flex-start' if halign == 'space-between' else halign
    return {"horizontal_alignment": halign, "vertical_alignment": valign,
            "horizontal_alignment_flex_direction_column": hcol,
            "vertical_alignment_flex_direction_column": valign}

def _foto(s, imagen, overlay=None):
    if not imagen: return s
    s["background_media"] = "image"; s["background_image"] = IMG_BASE + imagen
    s["background_image_position"] = "cover"
    if overlay:
        s["toggle_overlay"] = True; s["overlay_style"] = "solid"; s["overlay_color"] = overlay
    return s

def GROUP(children, direction='column', gap=12, halign='flex-start', valign='flex-start',
          width=None, bg=None, pad=(0, 0), padx=(0, 0), foto=None, overlay=None):
    s = {"content_direction": direction, "gap": gap, **_align(direction, halign, valign),
         "vertical_on_mobile": True, **_ancho('fill', '_mobile'),
         "padding-block-start": pad[0], "padding-block-end": pad[1],
         "padding-inline-start": padx[0], "padding-inline-end": padx[1]}
    s.update(_ancho(width))
    if bg: s["background_color"] = bg
    _foto(s, foto, overlay)
    return {"type": "group", "settings": s, "blocks": children}

def SECTION(children, gap=24, halign='center', pad=(48, 48), bg=None, direction='column',
            width='page-width', foto=None, overlay=None, alto='', valign='center'):
    s = {"content_direction": direction, "gap": gap, **_align(direction, halign, valign),
         "vertical_on_mobile": True, "section_width": width, "section_height": alto,
         "padding-block-start": pad[0], "padding-block-end": pad[1]}
    if bg: s["background_color"] = bg
    _foto(s, foto, overlay)
    return {"type": "section", "settings": s, "blocks": children}

def ICON(name, width=22):
    return {"type": "icon", "settings": {"icon": name, "width": width, "icon_color": TERRA}}

def KICK(txt, color=TERRA, align='left'):
    return T(f'<p>{txt}</p>', 'h6', align, 'none', color=color)

def _num(blocks):
    """(dict de bloques, block_order). Shopify no renderiza un bloque fuera de block_order."""
    out, orden = collections.OrderedDict(), []
    for i, b in enumerate(blocks):
        b = dict(b)
        clave = b.pop('_id', None) or f"b{i}_{b['type'].strip('_').replace('-', '_')}"
        hijos = b.get('blocks')
        if hijos:
            b['blocks'], sub = _num(hijos)
            if sub: b['block_order'] = sub
        else: b['blocks'] = {}
        out[clave] = b
        # Los bloques estáticos NO van en block_order: Horizon los coloca con content_for.
        if not b.get('static'): orden.append(clave)
    return out, orden

def STATIC(tipo, ident, settings, children=None):
    return {"type": tipo, "_id": ident, "static": True, "settings": settings, "blocks": children or []}

# ═══ La home ══════════════════════════════════════════════════════════════
def home():
    S = collections.OrderedDict()

    # 0 · Movimiento: bloque invisible, una sola vez. Sección sin alto.
    S["movimiento"] = SECTION(pad=(0, 0), gap=0, children=[
        {"type": "nativa-movimiento", "settings": {
            "encendido": True, "intensidad": "normal", "escalonado": True,
            "barra_activa": True, "barra_producto": "el-ritual",
            "barra_subtitulo": "ROCÍO 120 ml + AURA 50 ml", "barra_texto": "Ver", "prerender": True}},
    ])

    # 1 · Hero: editorial partido. Foto izquierda (LCP, sin animación), argumento derecha.
    S["hero"] = {"type": "media-with-content", "settings": {
        "media_position": "left", "media_width": "medium", "media_height": "80svh",
        "section_width": "full-width", "extend_media": True, "background_color": MARFIL,
        "padding-block-start": 0, "padding-block-end": 0},
        "blocks": [
            STATIC("_media-without-appearance", "media", {"media_type": "image", "image": IMG_BASE + HERO, "image_position": "cover"}),
            STATIC("_content-without-appearance", "content",
                   {"horizontal_alignment_flex_direction_column": "flex-start", "vertical_alignment_flex_direction_column": "center", "gap": 16}, [
                KICK('ROCÍO + AURA · Dos pasos · Cinco minutos al día'),
                T('<p>Hidratada en 30 segundos. Más pareja en 8 semanas.</p>', 'h1', 'left', 'normal'),
                T('<p>ROCÍO hidrata y calma la piel al instante. AURA trabaja el tono cada día y la defiende del aire seco, '
                  'el aire acondicionado y la contaminación. Resultado: piel que se ve descansada, uniforme y con luz.</p>',
                  'paragraph', 'left', 'normal'),
                GROUP(direction='row', gap=10, halign='flex-start', valign='center', children=[
                    KICK('Absorbe en 30 segundos'), KICK('Sin residuo'), KICK('Apta para piel sensible'), KICK('Pensada para fototipos III a V'),
                ]),
                GROUP(direction='row', gap=16, halign='flex-start', valign='center', children=[
                    BTN('Quiero mi Ritual', 'shopify://products/el-ritual'),
                    T('<p><a href="/pages/test-de-piel">¿Es para ti? Test de piel, 40 segundos</a></p>', 'paragraph', 'left', 'none'),
                ]),
                # Precio y coste por día calculados: correctos en cualquier moneda.
                {"type": "custom-liquid", "settings": {"custom_liquid":
                    "{%- assign k = all_products['el-ritual'] -%}{%- if k != blank -%}"
                    "<p class=\"h6\">{{ k.price | money }} · {{ k.price | divided_by: 52 | money }} al día · Envío gratis · 30 días de garantía</p>"
                    "{%- endif -%}"}},
            ]),
        ]}

    # 2 · Marquesina: specs que responden objeciones, en una línea lenta.
    S["marquesina"] = {"type": "marquee", "settings": {
        "movement_direction": "normal", "background_color": CACAO,
        "padding-block-start": 14, "padding-block-end": 14, "gap_between_elements": 56},
        "blocks": [T(f'<p>{x}</p>', 'h5', 'left', 'none', color=MARFIL) for x in
                   ('Absorbe en 30 segundos', 'Sin fragancia intensa', 'pH como el de tu piel', 'Un frasco dura 8 semanas', 'De día, termina con SPF')]}

    # 3 · Promesa: cuatro casillas con ícono, en cascada.
    def casilla(icono, txt):
        return GROUP(width='25%', gap=8, halign='center', children=[ICON(icono), T(f'<p>{txt}</p>', 'h6', 'center', 'none')])
    S["promesa"] = SECTION(direction='row', gap=20, halign='center', valign='center', pad=(18, 18), bg=LINO, children=[
        casilla('stopwatch', 'Absorbe en 30 segundos'), casilla('leaf', 'Sin fragancia intensa'),
        casilla('truck', 'Envío gratis con El Ritual'), casilla('return', '30 días de garantía'),
    ])

    # 4 · Beneficios: qué vas a notar y cuándo.
    def beneficio(titulo, cuerpo, activos):
        return GROUP(gap=6, children=[
            T(f'<p>{titulo}</p>', 'h4', 'left', 'none'),
            T(f'<p>{cuerpo}</p>', 'paragraph', 'left', 'none'),
            KICK(activos),
        ])
    S["beneficios"] = {"type": "media-with-content", "settings": {
        "media_position": "left", "media_width": "medium", "media_height": "60svh",
        "section_width": "page-width", "extend_media": False,
        "padding-block-start": 72, "padding-block-end": 72},
        "blocks": [
            STATIC("_media-without-appearance", "media", {"media_type": "image", "image": IMG_BASE + TEXTURA, "image_position": "cover"}),
            STATIC("_content-without-appearance", "content",
                   {"horizontal_alignment_flex_direction_column": "flex-start", "vertical_alignment_flex_direction_column": "center", "gap": 24}, [
                KICK('Qué vas a notar, y cuándo'),
                T('<p>Desde el primer uso. Más cada semana.</p>', 'h2', 'left', 'normal'),
                beneficio('Día 1 · Piel cómoda todo el día',
                          'Se acabó la tirantez de media tarde. ROCÍO absorbe en 30 segundos, no deja residuo y la piel se siente hidratada hasta la noche.',
                          'Agua de salvado de arroz · pantenol · ceramidas'),
                beneficio('Semana 4 · Textura más suave, brillo sano',
                          'La piel se ve más lisa y con luz propia, sin efecto graso. Es cuando la gente empieza a preguntarte qué te pusiste.',
                          'Niacinamida · beta-glucano · centella asiática'),
                beneficio('Semana 8 · Tono de aspecto más parejo',
                          'Las manchas se notan menos y el rostro se ve más uniforme. El tono va por ciclos de piel: el uso diario es lo que lo consigue.',
                          'Ácido tranexámico · alfa arbutina · ectoína en AURA'),
                T('<p>Con uso diario, mañana y noche. Cada piel va a su ritmo.</p>', 'h6', 'left', 'none'),
                BTN('Quiero mi Ritual', 'shopify://products/el-ritual'),
            ]),
        ]}

    # 5 · Productos: fichas reales de Horizon (galería del producto, precio vivo, añadir rápido).
    def ficha(handle, paso, descriptor, cuerpo):
        return {"type": "product-card", "settings": {"product": handle, "product_card_gap": 10, **_ancho('50%'), **_ancho('fill', '_mobile'),
                                                     "border": "none", "border_radius": 0},
                "blocks": [
                    {"type": "_product-card-gallery", "settings": {"image_ratio": "landscape", "border": "none", "border_radius": 0}},
                    KICK(paso),
                    {"type": "product-title", "settings": {"type_preset": "h3", "width": "100%", "alignment": "left"}},
                    T(f'<p>{descriptor}</p>', 'h6', 'left', 'none'),
                    {"type": "price", "settings": {"type_preset": "h5", "width": "100%", "alignment": "left", "show_sale_price_first": True}},
                    T(f'<p>{cuerpo}</p>', 'paragraph', 'left', 'none'),
                ]}
    S["productos"] = SECTION(gap=32, halign='center', pad=(72, 64), bg=LINO, children=[
        GROUP(gap=8, halign='center', width='fill', children=[
            KICK('Los dos pasos', align='center'),
            T('<p>Uno hidrata. El otro ilumina.</p>', 'h2', 'center', 'normal'),
            T('<p>Funcionan solos. Juntos, y en este orden, es cuando la piel cambia de verdad.</p>', 'paragraph', 'center', 'narrow'),
        ]),
        GROUP(direction='row', gap=40, halign='center', valign='flex-start', width='fill', children=[
            ficha('rocio', 'Paso 1', 'Hidrata y calma · Tónico lácteo · 120 ml',
                  'Agua de salvado de arroz fermentada como base. Absorbe en 30 segundos, no deja residuo y la piel queda cómoda hasta la noche. Para todo tipo de piel, incluida la sensible.'),
            ficha('aura', 'Paso 2', 'Ilumina y defiende · Sérum · 50 ml',
                  'Ácido tranexámico, alfa arbutina y niacinamida para un tono de aspecto más parejo, y ectoína para defender la piel del aire seco y la contaminación. Envase airless: los activos llegan intactos hasta la última pulsación.'),
        ]),
    ])

    # 6 · El ritual: imagen fija + cuatro pasos (bloques propios).
    def paso(n, titulo, texto, producto, duracion):
        return {"type": "nativa-paso", "settings": {"numero": n, "titulo": titulo, "texto": f'<p>{texto}</p>',
                                                    "mostrar_meta": True, "producto": producto, "duracion": duracion, "estilo": "numerado"}}
    S["ritual"] = SECTION(gap=0, halign='center', pad=(72, 72), children=[
        {"type": "nativa-relato", "settings": {"imagen": IMG_BASE + MANOS, "posicion": "izquierda", "alto": "medio", "separacion": 32},
         "blocks": [
            GROUP(gap=8, children=[KICK('Cómo se usa'), T('<p>Cinco minutos. Cuatro pasos. Cero complicación.</p>', 'h2', 'left', 'normal')]),
            paso('1', 'ROCÍO, sobre piel limpia y húmeda', 'Dos o tres pulsaciones. Absorbe en 30 segundos y deja la piel lista para lo que viene.', 'rocio', '30 s'),
            paso('2', 'AURA, una o dos pulsaciones', 'En la palma y después presionando sobre rostro y cuello. Sin frotar: se absorbe solo.', 'aura', '1 min'),
            paso('3', 'Veinte segundos de espera', 'Deja que AURA se asiente antes del siguiente paso. Es el único paso que no hace nada, y el que más se agradece.', 'nada', '20 s'),
            paso('4', 'De día, tu protector solar', 'AURA no es protector solar. El SPF cierra el ritual de la mañana y cuida lo que ganaste.', 'spf', 'de día, siempre'),
            GROUP(direction='row', gap=16, halign='flex-start', valign='center', children=[
                BTN('Quiero mi Ritual', 'shopify://products/el-ritual'),
                T('<p><a href="/pages/test-de-piel">Hacer el test de piel · 40 segundos</a></p>', 'paragraph', 'left', 'none'),
            ]),
         ]},
    ])

    # 7 · Calma: foto a sangre con velo, texto grande con revelado al scroll.
    S["calma"] = SECTION(width='full-width', foto=CALMA, overlay=VELO, alto='medium', gap=14, halign='center', pad=(96, 96), children=[
        KICK('Dos pasos. No diez.', color=MARFIL, align='center'),
        {"type": "jumbo-text", "settings": {"text": "Menos frascos. Mejor piel.", "font": "heading", "alignment": "center",
                                            "line_height": "1", "letter_spacing": "-0.03em", "case": "none",
                                            "text_effect": "reveal", "animation_repeat": False, "text_color": MARFIL}},
        T('<p>Un ritual de dos pasos se hace todos los días. Uno de diez se abandona en dos semanas.</p>', 'paragraph', 'center', 'narrow', color=MARFIL),
    ])

    # 8 · Activos: tira horizontal de ingredientes confirmados.
    def ing(nombre, texto, inci, rocio, aura):
        return {"type": "nativa-ingrediente", "settings": {"nombre": nombre, "texto": f'<p>{texto}</p>', "inci": inci,
                                                           "en_rocio": rocio, "en_aura": aura, "estilo": "tarjeta", "enlace": "/pages/ingredientes"}}
    S["activos"] = SECTION(gap=24, halign='flex-start', pad=(64, 64), bg=LINO, children=[
        GROUP(direction='row', gap=16, halign='space-between', valign='flex-end', width='fill', children=[
            GROUP(gap=8, children=[KICK('Lo que llevan'), T('<p>Siete activos. Ninguno de relleno.</p>', 'h2', 'left', 'normal')]),
            T('<p><a href="/pages/ingredientes">Ver todos los ingredientes</a></p>', 'paragraph', 'left', 'none'),
        ]),
        {"type": "nativa-tira", "settings": {"ancho": 19, "separacion": 16, "sangrar": True, "aria": "Activos de las fórmulas"}, "blocks": [
            ing('Agua de salvado de arroz', 'La base de la fórmula, entre 40 y 60 %. Es lo que da la textura lechosa y la sensación de piel hidratada.', 'Oryza sativa bran water', True, False),
            ing('Ácido tranexámico', 'Conocido por favorecer un tono de aspecto uniforme. Trabaja en equipo con la alfa arbutina y la niacinamida.', 'Tranexamic acid', False, True),
            ing('Alfa arbutina', 'Para que las manchas se noten menos con el uso constante. Suave, apto para pieles que se sienten sensibles.', 'Alpha-arbutin', False, True),
            ing('Niacinamida', 'Está en los dos pasos. Ayuda a que la piel se vea más pareja y se sienta cómoda.', 'Niacinamide', True, True),
            ing('Ectoína', 'Defensa diaria frente al estrés ambiental: aire seco, aire acondicionado, contaminación.', 'Ectoin', False, True),
            ing('Centella asiática', 'Calma y reconforta. Ideal para pieles que reaccionan con facilidad.', 'Centella asiatica extract', True, True),
            ing('Ceramidas', 'Refuerzan la sensación de una barrera sana. Hidratación que se siente todo el día.', 'Ceramide NP', True, False),
        ]},
    ])

    # 9 · Ahorro: cifras vivas.
    S["ahorro"] = SECTION(gap=0, halign='center', pad=(72, 72), children=[
        {"type": "nativa-ahorro", "settings": {
            "producto_1": "rocio", "desc_1": "Tónico lácteo · 120 ml", "producto_2": "aura", "desc_2": "Sérum · 50 ml", "kit": "el-ritual",
            "etiqueta_sueltos": "Por separado", "etiqueta_kit": "El Ritual · los dos pasos", "etiqueta_ahorro": "Ahorras",
            "nota": "<p>Un frasco de cada dura entre 7 y 8 semanas de uso diario. Los dos se acaban juntos.</p>",
            "mostrar_por_dia": True, "dias": 52,
            "mostrar_boton": True, "boton_texto": "Quiero mi Ritual", "pie": "Envío gratis · 30 días de garantía"}},
    ])

    # 10 · Comprar: producto destacado nativo (galería real, precio vivo, JSON-LD).
    S["comprar"] = {"type": "featured-product-information", "settings": {
        "product": "el-ritual", "content_width": "content-center-aligned", "desktop_media_position": "left", "equal_columns": False,
        "limit_details_width": True, "gap": 40, "background_color": LINO,
        "padding-block-start": 64, "padding-block-end": 64},
        "blocks": [
            STATIC("_featured-product-information-carousel", "media-gallery",
                   {"aspect_ratio": "1/1.25", "media_fit": "cover", "media_radius": 0, "extend_media": False, "zoom": True,
                    "slideshow_controls_style": "thumbnails", "slideshow_mobile_controls_style": "dots", "thumbnail_position": "bottom", "thumbnail_width": 64, "thumbnail_radius": 0}),
            STATIC("_product-details", "product-details",
                   {"width": "fill", "height": "fit", "details_position": "flex-start", "gap": 14, "sticky_details_desktop": True}, [
                KICK('El Ritual · ROCÍO 120 ml + AURA 50 ml'),
                {"type": "product-title", "settings": {"type_preset": "h2", "width": "100%", "alignment": "left"}},
                {"type": "price", "settings": {"type_preset": "h5", "width": "100%", "alignment": "left", "show_sale_price_first": True}},
                T('<p>· Hidratación que se siente desde el primer uso<br>· Tono de aspecto más parejo con el uso diario<br>'
                  '· Defensa diaria frente al aire seco y la contaminación<br>· Sin fragancia intensa, apto para piel sensible</p>', 'paragraph', 'left', 'normal'),
                {"type": "buy-buttons", "settings": {"stacking": False, "show_pickup_availability": False}},
                T('<p>Envío gratis · 30 días de garantía · De día, termina con SPF</p>', 'h6', 'left', 'none'),
            ]),
        ]}

    # 11 · Garantía y envío.
    S["garantia"] = {"type": "media-with-content", "settings": {
        "media_position": "right", "media_width": "medium", "media_height": "60svh",
        "section_width": "page-width", "extend_media": False,
        "padding-block-start": 72, "padding-block-end": 72},
        "blocks": [
            STATIC("_media-without-appearance", "media", {"media_type": "image", "image": IMG_BASE + CIRCULO, "image_position": "cover"}),
            STATIC("_content-without-appearance", "content",
                   {"horizontal_alignment_flex_direction_column": "flex-start", "vertical_alignment_flex_direction_column": "center", "gap": 16}, [
                KICK('30 días para probarlo en tu piel'),
                T('<p>Si no notas la diferencia, te devolvemos el dinero</p>', 'h2', 'left', 'normal'),
                T('<p>Treinta días desde que lo recibes. Sin devolver el frasco a medias ni explicar nada. En Australia llega en 3 a 5 días hábiles, con envío gratis.</p>', 'paragraph', 'left', 'normal'),
                BTN('Empezar sin riesgo', 'shopify://products/el-ritual', 'button-secondary'),
            ]),
        ]}

    # 12 · Preguntas frecuentes, ordenadas por objeción.
    def fila(preg, resp, abierta=False):
        return {"type": "_accordion-row", "settings": {"heading": preg, "open_by_default": abierta, "icon": "none"},
                "blocks": [T(f'<p>{resp}</p>', 'paragraph', 'left', 'none')]}
    S["faq"] = SECTION(gap=24, halign='center', pad=(64, 64), bg=LINO, children=[
        T('<p>Antes de que preguntes</p>', 'h2', 'center', 'normal'),
        {"type": "accordion", "settings": {"icon": "plus", "dividers": True, "type_preset": "h5"}, "blocks": [
            fila('¿Cuándo se nota?', 'La hidratación y la comodidad, desde el primer uso. La textura, en unas semanas. El tono de aspecto más parejo pide constancia: dos o tres meses de uso diario, porque la piel se renueva por ciclos.', True),
            fila('¿Sirve para piel sensible?', 'Sí. Las dos fórmulas evitan fragancias intensas y usan activos que la piel sensible tolera bien: pantenol, beta-glucano, ceramidas y alfa arbutina.'),
            fila('¿AURA reemplaza al protector solar?', 'No. AURA cuida el tono y defiende la piel del estrés ambiental, pero el SPF es un producto aparte y no negociable. De día, el ritual termina con él.'),
            fila('¿Cuánto dura cada frasco?', 'Entre 7 y 8 semanas con uso diario, los dos. Empiezan y se acaban juntos, así que no te quedas a medio ritual.'),
            fila('¿Por qué solo 1.000 rituales?', 'Es el primer lote. Preferimos producir poco y cuidar cada fórmula. Cuando se agote, el siguiente tarda unas semanas.'),
            fila('¿Cuándo llega?', 'En Australia, en 3 a 5 días hábiles, con envío gratis en El Ritual. El costo exacto para otros países aparece en el checkout antes de pagar.'),
            fila('¿Las fotos son del producto real?', 'Son renders de producción con el arte final del envase. La fotografía del frasco físico se publica en cuanto lleguen las muestras de preproducción.'),
        ]},
    ])

    # 13 · Cierre: hero nativo alineado abajo, con velo, botón y formulario.
    S["cierre"] = {"type": "hero", "settings": {
        "media_type_1": "image", "image_1": IMG_BASE + VENTANA, "media_type_2": "image",
        "stack_media_on_mobile": False, "custom_mobile_media": False,
        "content_direction": "row", "vertical_on_mobile": True, "horizontal_alignment": "space-between", "vertical_alignment": "flex-end",
        "gap": 40, "section_width": "full-width", "section_height": "large",
        "toggle_overlay": True, "overlay_color": VELO, "overlay_style": "solid",
        "padding-block-start": 64, "padding-block-end": 48},
        "blocks": [
            GROUP(width='52%', gap=14, children=[
                KICK('ROCÍO 120 ml + AURA 50 ml', color=MARFIL),
                T('<p>Empieza esta noche. Mañana la piel se siente distinta.</p>', 'h2', 'left', 'normal', color=MARFIL),
                T('<p>Dos pasos, cinco minutos, treinta días para decidir. Si no notas la diferencia, te devolvemos el dinero.</p>', 'paragraph', 'left', 'normal', color=MARFIL),
                BTN('Quiero mi Ritual', 'shopify://products/el-ritual'),
            ]),
            GROUP(width='40%', gap=10, children=[
                KICK('Avisos del lote', color=MARFIL),
                T('<p>Novedades del lote y consejos para sacarle más al ritual. Escribimos poco.</p>', 'paragraph', 'left', 'normal', color=MARFIL),
                {"type": "email-signup", "settings": {"width": "fill", "heading": "", "border_style": "all", "input_style": "default",
                                                      "border_width": 1, "border_radius": 2, "style_class": "button-secondary",
                                                      "display_type": "text", "label": "Avisarme", "integrated_button": False}},
            ]),
        ]}

    secciones = collections.OrderedDict()
    for k, sec in S.items():
        sec = dict(sec)
        if sec.get('blocks'):
            sec['blocks'], orden = _num(sec['blocks'])
            if orden: sec['block_order'] = orden
        else: sec['blocks'] = {}
        secciones[k] = sec
    return {"sections": secciones, "order": list(S.keys())}


# ═══ Barra de anuncio y pie ══════════════════════════════════════════════
ANUNCIOS = ["Envío gratis con El Ritual · 30 días de garantía", "Primer lote: 1.000 rituales"]

def _json_con_cabecera(p):
    src = open(p, encoding='utf-8').read()
    return src[:src.index('{')], json.loads(src[src.index('{'):], object_pairs_hook=collections.OrderedDict)

def aplicar_encabezado(root):
    p = os.path.join(root, 'sections/header-group.json'); head, data = _json_con_cabecera(p)
    for sec in data.get('sections', {}).values():
        if sec.get('type') != 'header-announcements': continue
        modelo = next(iter(sec['blocks'].values()), None)
        base = dict(modelo['settings']) if modelo else {}
        bloques, orden = collections.OrderedDict(), []
        for i, texto in enumerate(ANUNCIOS):
            k = f"anuncio_nativa_{i}"; bloques[k] = {"type": "_announcement", "settings": {**base, "text": texto}, "blocks": {}}; orden.append(k)
        sec['blocks'], sec['block_order'] = bloques, orden
    open(p, 'w', encoding='utf-8').write(head + json.dumps(data, indent=2, ensure_ascii=False) + "\n")

PIE_TEXTOS = {"<h2>Join our email list</h2>": "<h2>Avisos del lote</h2>",
              "<p>Get exclusive deals and early access to new products.</p>": "<p>Novedades del lote y consejos del ritual. Escribimos poco.</p>"}

def aplicar_pie(root):
    p = os.path.join(root, 'sections/footer-group.json'); head, data = _json_con_cabecera(p)
    redes = ('facebook_url', 'instagram_url', 'youtube_url', 'tiktok_url', 'twitter_url', 'pinterest_url', 'snapchat_url', 'tumblr_url', 'vimeo_url', 'linkedin_url', 'threads_url', 'x_url')
    def caminar(nodo):
        st = nodo.get('settings')
        if isinstance(st, dict):
            if st.get('text') in PIE_TEXTOS: st['text'] = PIE_TEXTOS[st['text']]
            if nodo.get('type') == 'email-signup': st['label'] = 'Avisarme'; st['heading'] = ''
            for r in redes:
                if r in st: st[r] = ''
        for hijo in (nodo.get('blocks') or {}).values(): caminar(hijo)
    for sec in data.get('sections', {}).values(): caminar(sec)
    open(p, 'w', encoding='utf-8').write(head + json.dumps(data, indent=2, ensure_ascii=False) + "\n")


# ═══ Autochequeos ════════════════════════════════════════════════════════
UMBRAL_AA = 4.5
def _hijos(nodo):
    """Claves de todos los hijos: los del block_order y los estáticos (que no van en él)."""
    orden = list(nodo.get('block_order', []))
    return orden + [k for k, b in nodo.get('blocks', {}).items() if b.get('static') and k not in orden]
def _lum(h):
    c = h.lstrip('#'); r, g, b = (int(c[i:i+2], 16) / 255 for i in (0, 2, 4))
    f = lambda v: v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4
    return 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(b)
def _ratio(a, b):
    hi, lo = sorted((_lum(a), _lum(b)), reverse=True); return (hi + 0.05) / (lo + 0.05)
def _sobre_blanco(hex8):
    c = hex8.lstrip('#'); r, g, b = (int(c[i:i+2], 16) for i in (0, 2, 4))
    a = int(c[6:8], 16) / 255 if len(c) >= 8 else 1.0
    m = lambda ch: round(ch * a + 255 * (1 - a)); return '#%02X%02X%02X' % (m(r), m(g), m(b))
SIN_VELO = 'FOTO-SIN-VELO'
TIPOS_TEXTO = {'text', 'product-title', 'price'}
def verificar_contraste(doc, verbose=True):
    fallos, revisados, fotos = [], 0, 0
    def caminar(nodo, fondo, ruta):
        nonlocal revisados, fotos
        st = nodo.get('settings', {})
        if st.get('background_media') == 'image' or (nodo.get('type') == 'hero' and st.get('image_1')):
            fotos += 1; velo = st.get('overlay_color') if st.get('toggle_overlay') else None
            fondo = _sobre_blanco(velo) if velo else SIN_VELO
        elif st.get('background_color'): fondo = st['background_color']
        if nodo.get('type') in TIPOS_TEXTO:
            tinta = st.get('text_color') or CACAO; revisados += 1
            if fondo == SIN_VELO: fallos.append((ruta, tinta, 'fotografia sin velo', 0.0))
            elif tinta.startswith('#'):
                r = _ratio(tinta, fondo)
                if r < UMBRAL_AA: fallos.append((ruta, tinta, fondo, r))
        for k in _hijos(nodo): caminar(nodo['blocks'][k], fondo, f"{ruta}/{k}")
    for nombre in doc['order']: caminar(doc['sections'][nombre], MARFIL, nombre)
    if verbose:
        print(f"Contraste: {revisados} nodos de texto contra su fondo heredado ({fotos} superficies con foto, medidas contra el velo sobre blanco).")
        for ruta, t, f_, r in fallos: print(f"    FALLA {ruta}: {t} sobre {f_}" + (f" = {r:.2f}:1" if r else ""))
        if not fallos: print(f"  todos >= {UMBRAL_AA}:1 OK")
    return fallos

def _leer_esquemas(root):
    def cargar(ruta):
        txt = open(ruta, encoding='utf-8').read()
        m = re.search(r'\{%\s*schema\s*%\}(.*?)\{%\s*endschema\s*%\}', txt, re.S)
        if not m: return None
        sch = json.loads(m.group(1)); return {i['id']: i for i in sch.get('settings', []) if 'id' in i}
    secciones, bloques = {}, {}
    for carpeta, destino in (('sections', secciones), ('blocks', bloques)):
        for f in sorted(os.listdir(os.path.join(root, carpeta))):
            if f.endswith('.liquid'):
                sch = cargar(os.path.join(root, carpeta, f))
                if sch is not None: destino[f[:-7]] = sch
    return secciones, bloques

def verificar_esquema(root, doc, verbose=True):
    secciones, bloques = _leer_esquemas(root); fallos, revisados = [], 0
    def caminar(nodo, ruta, es_seccion):
        nonlocal revisados
        tipo = nodo.get('type'); sch = (secciones if es_seccion else bloques).get(tipo)
        if sch is None: fallos.append((ruta, tipo, 'no existe un esquema para este tipo'))
        else:
            for clave, valor in (nodo.get('settings') or {}).items():
                revisados += 1; it = sch.get(clave)
                if it is None: fallos.append((ruta, tipo, f'`{clave}` no existe en el esquema')); continue
                if it['type'] == 'select' and isinstance(valor, str):
                    opciones = {o['value'] for o in it.get('options', [])}
                    if valor not in opciones: fallos.append((ruta, tipo, f'`{clave}` = {valor!r} no es una opcion valida'))
                elif it['type'] == 'range' and isinstance(valor, (int, float)):
                    mn, mx = it.get('min'), it.get('max')
                    if mn is not None and mx is not None and not (mn <= valor <= mx): fallos.append((ruta, tipo, f'`{clave}` = {valor} fuera de {mn}..{mx}'))
        for k in _hijos(nodo): caminar(nodo['blocks'][k], f"{ruta}/{k}", False)
    for nombre in doc['order']: caminar(doc['sections'][nombre], nombre, True)
    if verbose:
        print(f"Esquema: {revisados} ajustes revisados contra los schema del tema.")
        for ruta, tipo, msg in fallos: print(f"    INVALIDO {ruta} [{tipo}]: {msg}")
        if not fallos: print("  todos validos OK")
    return fallos

def verificar_anidamiento(root, doc, verbose=True):
    """Cada bloque dinámico tiene que estar admitido por el `blocks` del esquema de su padre."""
    def cargar(ruta):
        m = re.search(r'\{%\s*schema\s*%\}(.*?)\{%\s*endschema\s*%\}', open(ruta, encoding='utf-8').read(), re.S)
        return [b.get('type') for b in json.loads(m.group(1)).get('blocks', [])] if m else None
    admite = {}
    for carpeta in ('sections', 'blocks'):
        for f in os.listdir(os.path.join(root, carpeta)):
            if f.endswith('.liquid'):
                a = cargar(os.path.join(root, carpeta, f))
                if a is not None: admite[(carpeta, f[:-7])] = a
    fallos = []
    def caminar(nodo, ruta, padre):
        t = nodo['type']
        if padre is not None and not nodo.get('static'):
            ok = ('@theme' in padre and not t.startswith('_')) or t in padre
            if not ok: fallos.append((ruta, t))
        mio = admite.get(('blocks', t)) if padre is not None else admite.get(('sections', t))
        for k in nodo.get('block_order', []): caminar(nodo['blocks'][k], f"{ruta}/{k}", mio or [])
        for k, b in nodo.get('blocks', {}).items():
            if b.get('static'): caminar(b, f"{ruta}/{k}", mio or [])
    for k in doc['order']: caminar(doc['sections'][k], k, None)
    if verbose:
        print(f"Anidamiento: {'todos los bloques admitidos por su padre OK' if not fallos else str(len(fallos)) + ' INVALIDOS'}")
        for ruta, t in fallos: print(f"    {ruta}: el padre no admite `{t}`")
    return fallos

def verificar_rangos(root, verbose=True):
    """Shopify rechaza en silencio un archivo cuyo ajuste `range` tenga más de 101 pasos ((max-min)/step)."""
    import glob
    fallos = []
    for f in glob.glob(os.path.join(root, 'blocks', 'nativa-*.liquid')) + glob.glob(os.path.join(root, 'sections', 'nativa-*.liquid')):
        m = re.search(r'\{%\s*schema\s*%\}(.*?)\{%\s*endschema\s*%\}', open(f, encoding='utf-8').read(), re.S)
        if not m: continue
        for st in json.loads(m.group(1)).get('settings', []):
            if st.get('type') == 'range':
                pasos = (st['max'] - st['min']) / st.get('step', 1)
                if pasos > 101: fallos.append((os.path.basename(f), st['id'], pasos))
    if verbose:
        print(f"Rangos: {'todos con <= 101 pasos OK' if not fallos else str(len(fallos)) + ' INVALIDOS'}")
        for f, i, p in fallos: print(f"    {f} `{i}`: {p:.0f} pasos (Shopify descarta el archivo entero)")
    return fallos

def main(root=ROOT):
    doc = home()
    if verificar_rangos(root): sys.exit("Build detenido.")
    fallos = verificar_contraste(doc); invalidos = verificar_esquema(root, doc); anid = verificar_anidamiento(root, doc)
    if fallos or invalidos or anid: sys.exit("Build detenido.")
    p = os.path.join(root, 'templates/index.json')
    head = open(p, encoding='utf-8').read(); head = head[:head.index('{')]
    open(p, 'w', encoding='utf-8').write(head + json.dumps(doc, indent=2, ensure_ascii=False) + "\n")
    aplicar_encabezado(root); aplicar_pie(root)
    n_secs = len(doc['order']); n_blocks = sum(json.dumps(s).count('"type"') for s in doc['sections'].values())
    print(f"templates/index.json escrito: {n_secs} secciones, {n_blocks} bloques. Barra de anuncio y pie en español.")

if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else ROOT)
