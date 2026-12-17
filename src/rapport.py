"""Rapport PowerPoint (10 diapositives) — python-pptx.

Usage : python -m src.rapport
Tous les chiffres et graphiques sont recalculés depuis data_processed/ avec les filtres par défaut
du tableau de bord (établissements de dépôt et de crédit, statuts « en activité » + « non renseigné »).
Graphiques natifs PowerPoint (modifiables) ; cartes et matrice en images matplotlib.
"""
from __future__ import annotations

import pandas as pd
from pptx import Presentation
from pptx.chart.data import CategoryChartData
from pptx.dml.color import RGBColor
from pptx.enum.chart import (XL_CHART_TYPE, XL_LABEL_POSITION, XL_LEGEND_POSITION, XL_MARKER_STYLE,
                            XL_TICK_LABEL_POSITION, XL_TICK_MARK)
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Emu, Inches, Pt

from . import config as C
from . import figures as FIG
from . import indicators as I
from . import recommandations as R
from . import theme as TH
from .data import charger_tout, populations
from .formatage import compact, entier, km, nombre, pct, pp

SORTIE = C.OUTPUTS_DIR / "rapport_inclusion_numerique_togo.pptx"
POLICE = "Calibri"
W, H = 13.333, 7.5


def _t(x: str) -> str:
    """Espace fine insécable → insécable classique (mieux rendue par PowerPoint et WPS)."""
    return str(x).replace(" ", " ")


def rgb(h: str) -> RGBColor:
    return RGBColor.from_string(h.lstrip("#").upper())


INK, INK2, MUTED = rgb(TH.INK), rgb(TH.INK_2), rgb(TH.MUTED)
VERT, VERT_F, OR, INDIGO, ROUGE = rgb(TH.GREEN_700), rgb(TH.VERT_FONCE), rgb(TH.GOLD), rgb(TH.INDIGO), rgb(TH.CRITIQUE)
BLANC, TEINTE, LIGNE = rgb("#FFFFFF"), rgb(TH.MENTHE), rgb(TH.LINE)
ARMOIRIES = C.ASSETS_DIR / "armoiries.png"


# ======================================================================================
# Primitives
# ======================================================================================
def texte(slide, x, y, w, h, paragraphes, taille=14, couleur=INK, gras=False, align=PP_ALIGN.LEFT,
          ancre=MSO_ANCHOR.TOP, interligne=1.08, espace_apres=0):
    """paragraphes : str, ou liste de paragraphes ; un paragraphe = str ou liste de (texte, {style})."""
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    tf.vertical_anchor = ancre
    if isinstance(paragraphes, str):
        paragraphes = [paragraphes]
    for i, par in enumerate(paragraphes):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        p.line_spacing = interligne
        p.space_after = Pt(espace_apres)
        runs = [(par, {})] if isinstance(par, str) else par
        for t, st in runs:
            r = p.add_run()
            r.text = _t(t)
            f = r.font
            f.name = POLICE
            f.size = Pt(st.get("taille", taille))
            f.bold = st.get("gras", gras)
            f.italic = st.get("italique", False)
            f.color.rgb = st.get("couleur", couleur)
    return tb


def boite(slide, x, y, w, h, fond=TEINTE, rayon=0.08, ligne=None):
    s = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    s.adjustments[0] = rayon
    s.fill.solid()
    s.fill.fore_color.rgb = fond
    if ligne is None:
        s.line.fill.background()
    else:
        s.line.color.rgb = ligne
        s.line.width = Pt(0.75)
    s.shadow.inherit = False
    s.text_frame.text = ""
    return s


def pastille(slide, x, y, d, fond, libelle, couleur=BLANC, taille=12):
    s = slide.shapes.add_shape(MSO_SHAPE.OVAL, Inches(x), Inches(y), Inches(d), Inches(d))
    s.fill.solid()
    s.fill.fore_color.rgb = fond
    s.line.fill.background()
    s.shadow.inherit = False
    tf = s.text_frame
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    r = p.add_run()
    r.text = _t(libelle)
    r.font.name, r.font.size, r.font.bold, r.font.color.rgb = POLICE, Pt(taille), True, couleur
    return s


def bandeau(slide):
    """Filet vert en tête de diapositive (couverture et conclusion)."""
    r = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, Inches(W), Inches(0.14))
    r.fill.solid()
    r.fill.fore_color.rgb = VERT_F
    r.line.fill.background()
    r.shadow.inherit = False


def fond(slide, couleur):
    bg = slide.background.fill
    bg.solid()
    bg.fore_color.rgb = couleur


def entete(slide, numero: int, rubrique: str, titre: str, message: str = ""):
    texte(slide, 0.6, 0.42, 9, 0.3, [[(f"{numero:02d}  ·  ", {"couleur": OR, "gras": True}),
                                      (rubrique.upper(), {"couleur": VERT, "gras": True})]], taille=11)
    texte(slide, 0.6, 0.72, 12.1, 0.9, titre, taille=28 if len(titre) <= 64 else 24, gras=True, couleur=INK, interligne=1.0)
    if message:
        texte(slide, 0.6, 1.55, 12.1, 0.5, message, taille=14, couleur=INK2)


def pied(slide, sources: str, numero: int, sombre: bool = False):
    c = rgb("#9FB8AA") if sombre else MUTED
    texte(slide, 0.6, 7.02, 11.2, 0.3, "Sources : " + sources, taille=9, couleur=c)
    texte(slide, 12.2, 7.02, 0.55, 0.3, str(numero), taille=9, couleur=c, align=PP_ALIGN.RIGHT)


def chiffre(slide, x, y, w, valeur, libelle, couleur=VERT, taille=34, taille_lib=11.5, couleur_lib=INK2):
    texte(slide, x, y, w, 0.62, valeur, taille=taille, gras=True, couleur=couleur, interligne=1.0)
    texte(slide, x, y + 0.66, w, 0.6, libelle, taille=taille_lib, couleur=couleur_lib)


def image(slide, chemin, x, y, w=None, h=None):
    if chemin is None or not chemin.exists():
        boite(slide, x, y, w or 3, h or 3, fond=TEINTE)
        texte(slide, x + 0.2, y + 0.2, (w or 3) - 0.4, 1, C.NON_DISPONIBLE, taille=11, couleur=MUTED)
        return
    slide.shapes.add_picture(str(chemin), Inches(x), Inches(y), Inches(w) if w else None, Inches(h) if h else None)


def _axe(ax, taille=10, format_nombre=None, visible=True, grille=True):
    ax.tick_labels.font.size = Pt(taille)
    ax.tick_labels.font.name = POLICE
    ax.tick_labels.font.color.rgb = MUTED
    if visible:
        ax.format.line.color.rgb = rgb(TH.AXIS)
    else:
        ax.format.line.fill.background()
    if format_nombre:
        ax.tick_labels.number_format = format_nombre
        ax.tick_labels.number_format_is_linked = False
    if hasattr(ax, "has_major_gridlines"):
        ax.has_major_gridlines = grille
        if grille:
            ax.major_gridlines.format.line.color.rgb = rgb(TH.GRID)
            ax.major_gridlines.format.line.width = Pt(0.75)


def graphe(slide, type_, x, y, w, h, categories, series: dict[str, list], couleurs: list[str], legende=True,
           format_valeurs=None, etiquettes=False, format_etiquettes="#,##0", taille=10):
    cd = CategoryChartData()
    cd.categories = categories
    for nom, vals in series.items():
        cd.add_series(nom, vals)
    gf = slide.shapes.add_chart(type_, Inches(x), Inches(y), Inches(w), Inches(h), cd)
    ch = gf.chart
    ch.font.name, ch.font.size = POLICE, Pt(taille)
    ch.font.color.rgb = INK2
    ch.has_title = False
    ch.has_legend = legende and len(series) > 1
    if ch.has_legend:
        ch.legend.position = XL_LEGEND_POSITION.TOP
        ch.legend.include_in_layout = False
        ch.legend.font.size = Pt(taille)
        ch.legend.font.color.rgb = INK2
    plot = ch.plots[0]
    for s, coul in zip(plot.series, couleurs):
        if type_ in (XL_CHART_TYPE.LINE_MARKERS, XL_CHART_TYPE.LINE):
            s.format.line.color.rgb = rgb(coul)
            s.format.line.width = Pt(2.25)
            s.smooth = False
            s.marker.style = XL_MARKER_STYLE.CIRCLE
            s.marker.size = 6
            s.marker.format.fill.solid()
            s.marker.format.fill.fore_color.rgb = rgb(coul)
            s.marker.format.line.color.rgb = BLANC
        else:
            s.format.fill.solid()
            s.format.fill.fore_color.rgb = rgb(coul)
            s.format.line.color.rgb = BLANC
            s.format.line.width = Pt(1)
    if etiquettes:
        plot.has_data_labels = True
        dl = plot.data_labels
        dl.number_format = format_etiquettes
        dl.number_format_is_linked = False
        dl.font.size = Pt(taille - 0.5)
        dl.font.color.rgb = INK2
        if type_ in (XL_CHART_TYPE.COLUMN_CLUSTERED, XL_CHART_TYPE.BAR_CLUSTERED):
            dl.position = XL_LABEL_POSITION.OUTSIDE_END
    _axe(ch.category_axis, taille, visible=True, grille=False)
    _axe(ch.value_axis, taille, format_valeurs, visible=False, grille=True)
    return ch


def masquer_axe(ax):
    ax.visible = False
    ax.has_major_gridlines = False
    ax.tick_label_position = XL_TICK_LABEL_POSITION.NONE
    ax.major_tick_mark = XL_TICK_MARK.NONE


def etiquettes(ch, textes: list[str], position=XL_LABEL_POSITION.OUTSIDE_END, taille=10):
    serie = ch.plots[0].series[0]
    vals = [v for v in serie.values if v is not None]
    if vals:
        ch.value_axis.minimum_scale = 0
        ch.value_axis.maximum_scale = max(vals) * 1.22
    for i, txt in enumerate(textes):
        etiquette_point(serie, i, txt, taille=taille, couleur=INK2, position=position)


def etiquette_point(serie, idx: int, txt: str, taille=11, couleur=INK, position=XL_LABEL_POSITION.RIGHT):
    dl = serie.points[idx].data_label
    dl.has_text_frame = True
    dl.text_frame.text = _t(txt)
    dl.position = position
    for p in dl.text_frame.paragraphs:
        for r in p.runs:
            r.font.size, r.font.bold, r.font.color.rgb, r.font.name = Pt(taille), True, couleur, POLICE


def tableau(slide, x, y, w, h, entetes, lignes, largeurs, taille=10.5, taille_entete=10):
    t = slide.shapes.add_table(len(lignes) + 1, len(entetes), Inches(x), Inches(y), Inches(w), Inches(h)).table
    t.rows[0].height = Inches(0.45)
    for rg in list(t.rows)[1:]:
        rg.height = Emu(int((Inches(h) - Inches(0.45)) / max(len(lignes), 1)))
    for j, lw in enumerate(largeurs):
        t.columns[j].width = Inches(lw)
    for i, rangee in enumerate([entetes] + lignes):
        for j, val in enumerate(rangee):
            c = t.cell(i, j)
            c.margin_left = c.margin_right = Inches(0.08)
            c.margin_top = c.margin_bottom = Inches(0.04)
            c.vertical_anchor = MSO_ANCHOR.MIDDLE
            c.fill.solid()
            c.fill.fore_color.rgb = VERT_F if i == 0 else (BLANC if i % 2 else TEINTE)
            tf = c.text_frame
            tf.word_wrap = True
            runs = [(val, {})] if isinstance(val, str) else val
            p = tf.paragraphs[0]
            for txt, st in runs:
                r = p.add_run()
                r.text = _t(txt)
                r.font.name = POLICE
                r.font.size = Pt(taille_entete if i == 0 else st.get("taille", taille))
                r.font.bold = i == 0 or st.get("gras", False)
                r.font.color.rgb = BLANC if i == 0 else st.get("couleur", INK)
    return t


def _enchainer(txt: str) -> str:
    """« A | B | C » → « A ; b ; c »."""
    parts = txt.split(" | ")
    return " ; ".join([parts[0]] + [q[:1].lower() + q[1:] for q in parts[1:]])


def notes(slide, txt: str):
    slide.notes_slide.notes_text_frame.text = txt


# ======================================================================================
# Calculs (identiques au tableau de bord, filtres par défaut)
# ======================================================================================
def calculs() -> dict:
    T = charger_tout()
    pop = populations(T)
    f = I.Filtres()
    ag = I.filtrer_agents(T["agents"], f)
    fi = I.filtrer_finance(T["finance"], f)
    total = int(T["pop_commune"].population.sum())
    nat = I.synthese_nationale(ag, fi, total)
    reg = I.table_territoriale("region", ag, fi, pop, f)
    pref = I.table_territoriale("prefecture", ag, fi, pop, f)
    com = I.table_territoriale("commune", ag, fi, pop, f)
    bm = I.phases_internet(T["internet_bm"])
    tel = T["telecom"]
    S = lambda k: I.serie(tel, k)
    hhi = I.hhi_parts(tel).set_index("annee")
    mm_seul = com[com.statut_couverture == I.STATUT_MM_SEUL].sort_values("population", ascending=False)
    bandes = I.bandes_distance(ag)
    cant = I.presence_canton(ag, fi, f)
    reco_c = R.generer(com, "commune", nat["hab_par_agent"], nat["hab_par_etab"])
    reco_p = R.generer(pref, "prefecture", nat["hab_par_agent"], nat["hab_par_etab"])
    ctrl = T["controles"]
    s = bm.set_index("annee").valeur_pct
    comp = I.complementarite(com)
    tables = {e: I.table_territoriale("commune", ag, fi, pop, f, seuil_km=e) for e in R.VARIANTES["eloignement_km"]}
    sens = R.sensibilite(tables, "commune", nat["hab_par_agent"], nat["hab_par_etab"])
    return dict(T=T, f=f, ag=ag, fi=fi, total=total, nat=nat, reg=reg, pref=pref, com=com, bm=bm, s=s, tel=tel, S=S, hhi=hhi,
                mm_seul=mm_seul, bandes=bandes, cant=cant, reco_c=reco_c, reco_p=reco_p, ctrl=ctrl, comp=comp, sens=sens,
                avant=(s[2017] - s[2013]) / 4, apres=(s[2022] - s[2017]) / 5,
                pic=bm.loc[bm.variation_pp.idxmax()])


# ======================================================================================
# Diapositives
# ======================================================================================
def construire() -> Path:
    K = calculs()
    C.FIGURES_DIR.mkdir(parents=True, exist_ok=True)
    f_carte = FIG.carte_hab_etab(K["pref"], K["fi"], C.FIGURES_DIR / "carte_hab_par_etablissement.png")
    f_mm = FIG.carte_mm_seul(K["ag"], K["com"], K["fi"], I.STATUT_MM_SEUL, C.FIGURES_DIR / "carte_communes_mm_seul.png")
    f_mat = FIG.matrice(K["pref"], 12, C.FIGURES_DIR / "matrice_prefectures.png")

    prs = Presentation()
    prs.slide_width, prs.slide_height = Inches(W), Inches(H)
    vierge = prs.slide_layouts[6]
    nat, s, S, hhi = K["nat"], K["s"], K["S"], K["hhi"]
    mm = K["mm_seul"]
    part_mm = 100 * mm.population.sum() / K["total"]
    src_pts = "Géoportail PRISE 2021/22 (agents) · géoportail, extraction 01/2025 (établissements) · RGPH-5 2022"

    # ---------------------------------------------------------------- 1. Titre et objectif
    sl = prs.slides.add_slide(vierge)
    bandeau(sl)
    image(sl, ARMOIRIES, 0.8, 0.55, h=1.45)
    texte(sl, 1.95, 0.95, 8, 0.35, "DÉFI 2 · ÉCONOMIE NUMÉRIQUE", taille=12, gras=True, couleur=VERT_F)
    texte(sl, 1.95, 1.3, 8, 0.35, "Rapport d'analyse et tableau de bord interactif", taille=12, couleur=INK2)
    texte(sl, 0.8, 2.3, 11.5, 1.5, "Adoption du numérique et inclusion financière par le mobile money au Togo",
          taille=38, gras=True, couleur=INK, interligne=1.0)
    texte(sl, 0.8, 3.8, 10.5, 0.9, "Objectif : mesurer, à partir des seules données disponibles, où le réseau d'agents mobile money "
          "supplée l'absence d'offre financière formelle — et où agir en priorité.", taille=16, couleur=INK2)
    for i, (v, l, c) in enumerate([
        (f"{nombre(s[2022])} %", "de la population utilise Internet (2022)", VERT_F),
        (entier(nat["agents"]), "agents mobile money géolocalisés (2021/22)", VERT_F),
        (f"{len(mm)} communes", f"sans établissement de dépôt/crédit recensé ({entier(mm.population.sum())} hab.)", ROUGE),
    ]):
        x = 0.8 + i * 4.05
        boite(sl, x, 4.9, 3.8, 1.65, fond=TEINTE, rayon=0.06, ligne=LIGNE)
        chiffre(sl, x + 0.3, 5.08, 3.3, v, l, couleur=c, taille=30)
    pied(sl, "RGPH-5 2022 (INSEED) · Géoportail PRISE · Banque mondiale (WDI/UIT) · séries sectorielles télécoms 2013–2019. "
             "Aucune valeur imputée.", 1)
    notes(sl, "Les trois chiffres sont recalculés par src/rapport.py depuis data_processed/ : WDI 2022 ; nombre de lignes du fichier "
              "agents ; communes (unités RGPH-5) avec agents > 0 et établissements (banque, micro-finance, mutuelle ; statuts en activité "
              "ou non renseigné) = 0.")

    # ---------------------------------------------------------------- 2. Problématique
    sl = prs.slides.add_slide(vierge)
    entete(sl, 2, "Problématique et enjeux", "Un réseau de proximité dense, une offre financière formelle rare",
           "Le mobile money peut-il compenser l'absence de banques et d'IMF ? Où l'accès reste-t-il fragile ?")
    cartes = [
        ("1", VERT, "Adoption du numérique", f"{nombre(s[2022])} %", f"des Togolais utilisent Internet en 2022, contre {nombre(s[2013])} % en 2013 ; "
         f"{pct(100 * S('T abonnés Internet mobiles (Toutes technologies)')[2019] / S('T abonnés Internet Fixe et Mobile (Toutes technologies)')[2019], 0)} "
         "des abonnements Internet sont mobiles (2019)."),
        ("2", OR, "Réseau mobile money", entier(nat["agents"]), f"agents présents dans les {K['ag'].commune.nunique()} communes, soit "
         f"{entier(nat['hab_par_agent'])} habitants par agent."),
        ("3", ROUGE, "Offre financière formelle", entier(nat["etablissements"]), f"établissements de dépôt/crédit : "
         f"{entier(nat['hab_par_etab'])} habitants par établissement, aucun dans {len(mm)} communes."),
    ]
    for i, (n, coul, titre, val, desc) in enumerate(cartes):
        x = 0.6 + i * 4.1
        boite(sl, x, 2.35, 3.85, 3.35, fond=TEINTE)
        pastille(sl, x + 0.3, 2.6, 0.5, coul, n, taille=14)
        texte(sl, x + 0.95, 2.66, 2.7, 0.4, titre, taille=15, gras=True)
        texte(sl, x + 0.3, 3.35, 3.3, 0.8, val, taille=40, gras=True, couleur=coul if coul != OR else rgb("#8A5A0E"))
        texte(sl, x + 0.3, 4.25, 3.3, 1.35, desc, taille=13, couleur=INK2)
    boite(sl, 0.6, 5.95, 12.1, 0.8, fond=rgb("#FBE9E7"))
    texte(sl, 0.9, 6.07, 11.6, 0.6, [[("Enjeu : ", {"gras": True, "couleur": ROUGE}),
                                      (f"{nombre(nat['agents_par_etab'], 0)} agents MM pour un établissement financier. Là où aucun établissement "
                                       "n'est recensé, l'agent MM est le seul point d'accès physique à un service financier.", {})]],
          taille=14, ancre=MSO_ANCHOR.MIDDLE)
    pied(sl, "Banque mondiale (WDI/UIT) · " + src_pts, 2)
    notes(sl, "Habitants par agent = population RGPH-5 2022 ÷ agents ; habitants par établissement = population ÷ établissements de "
              "dépôt/crédit ; agents par établissement = agents ÷ établissements.")

    # ---------------------------------------------------------------- 3. Données, méthode et qualité
    sl = prs.slides.add_slide(vierge)
    ctrl = K["ctrl"]
    sens = K["sens"]
    entete(sl, 3, "Données, périmètre et règles de qualité", "Des données sourcées, des indicateurs simples, des seuils testés",
           f"8 fichiers de data/ (et les contours préfectoraux du Défi 1) ; aucune valeur imputée ; {len(ctrl)} contrôles automatiques, "
           f"{(ctrl.resultat == 'OK').sum()} conformes.")
    texte(sl, 0.6, 2.2, 4.3, 0.3, "Données", taille=13, gras=True, couleur=VERT_F)
    tableau(sl, 0.6, 2.55, 4.3, 2.75, ["Source", "Contenu", "Période"], [
        ["Agents mobile money", f"{entier(len(K['T']['agents']))} points GPS", "2021/22"],
        ["Établissements financiers", f"{entier(len(K['T']['finance']))} points ({entier(nat['etablissements'])} dépôt/crédit)", "extr. 01/2025"],
        ["Population RGPH-5", f"{len(K['com'])} communes, 39 préfectures", "2022"],
        ["Internet (Banque mondiale)", "% de la population, national", "1960–2022"],
        ["Séries télécoms", "abonnés, parts, CA, national", "2013–2019"],
    ], [1.5, 1.85, 0.95], taille=10, taille_entete=10)
    texte(sl, 0.6, 5.4, 4.3, 0.5, [[("98,4 % ", {"gras": True, "couleur": VERT}),
                                    ("des agents situés dans la préfecture qu'ils déclarent ; ratios calculés aux niveaux commune, "
                                     "préfecture, région (appariement population × canton non fiable).", {})]], taille=10.5, couleur=INK2)
    texte(sl, 5.25, 2.2, 7.45, 0.3, "Indicateurs, critères de priorité et seuils", taille=13, gras=True, couleur=VERT_F)
    ref = nat["hab_par_agent"]
    tableau(sl, 5.25, 2.55, 7.45, 3.35, ["Indicateur", "Définition", "Seuil retenu"], [
        [[("Habitants par point", {"gras": True})], "Population RGPH-5 2022 ÷ agents (ou établissements)",
         f"Réf. nationale : {entier(ref)} / {entier(nat['hab_par_etab'])}"],
        [[("Distance", {"gras": True})], "De chaque agent au 1er établissement, à vol d'oiseau",
         f"Éloigné > {C.SEUIL_ELOIGNEMENT_KM} km ({pct(nat['part_eloignes_pct'], 0)} des agents)"],
        [[("A · Aucun établissement", {"gras": True})], "Agents présents, aucun point de dépôt/crédit", "0 établissement"],
        [[("B · Peu d'agents", {"gras": True})], "Habitants par agent très au-dessus de la référence",
         f"> {nombre(R.MULTIPLE_REFERENCE, 0)} × réf. ({entier(R.MULTIPLE_REFERENCE * ref)})"],
        [[("C · Éloignement", {"gras": True})], "Distance médiane des agents au 1er établissement", f"> {R.SEUIL_DISTANCE_KM} km"],
        [[("D · Dispersion", {"gras": True})], "Établissement présent, agents majoritairement loin",
         f"≥ {R.SEUIL_PART_ELOIGNES} % à > {C.SEUIL_ELOIGNEMENT_KM} km"],
        [[("Priorité", {"gras": True})], "Nombre de critères A à D remplis", "3 → priorité 1"],
        [[("Rang moyen (diap. 8)", {"gras": True})], "Moyenne des rangs centiles de 4 indicateurs", "Poids égaux"],
    ], [1.95, 3.4, 2.1], taille=10, taille_entete=10)
    stables = int((sens.conservees == sens.reference).sum())
    boite(sl, 0.6, 6.05, 12.1, 0.82, fond=TEINTE)
    texte(sl, 0.85, 6.1, 11.7, 0.72, [[("Seuils testés : ", {"gras": True, "couleur": VERT}),
                                       (f"éloignement {'/'.join(str(v) for v in R.VARIANTES['eloignement_km'])} km, distance médiane "
                                        f"{'/'.join(str(v) for v in R.VARIANTES['distance_km'])} km, multiple "
                                        f"{'/'.join(nombre(v, 1).replace(',0', '') for v in R.VARIANTES['multiple'])} × : dans {stables} "
                                        f"combinaisons sur {len(sens)}, les {int(sens.reference.iloc[0])} communes de priorité 1 le restent toutes. "
                                        "La liste prioritaire ne tient pas à un choix de seuil.", {})]],
          taille=12, couleur=INK2, ancre=MSO_ANCHOR.MIDDLE)
    pied(sl, "data/ (8 fichiers) · contours COD-AB OCHA via Défi 1 · formules et 47 contrôles : methodologie_et_limites.md", 3)
    notes(sl, "Chaîne : lecture brute → normalisation des noms → rattachement GPS à la préfecture (contrôle 98,4 %) → appariement à la "
              "population communale RGPH-5 (116 unités, Danyi 1 + 2 fusionnées) → indicateurs. ARPU exclu (unité incohérente). "
              "Test de sensibilité : les critères sont recalculés pour chaque combinaison des trois seuils ; « conservées » = communes "
              "de priorité 1 de référence encore en priorité 1.")

    # ---------------------------------------------------------------- 4. Internet
    sl = prs.slides.add_slide(vierge)
    entete(sl, 4, "Évolution de l'usage d'Internet",
           f"L'usage d'Internet s'accélère après 2017 : {pp(K['avant'])} par an, puis {pp(K['apres'])}",
           f"Individus utilisant Internet, % de la population — de {nombre(s[2013])} % (2013) à {nombre(s[2022])} % (2022).")
    d = K["bm"][K["bm"].annee >= 2005]
    ch = graphe(sl, XL_CHART_TYPE.LINE_MARKERS, 0.5, 2.15, 8.3, 4.7, [str(a) for a in d.annee],
                {"Individus utilisant Internet (%)": [round(v, 2) for v in d.valeur_pct]}, [TH.GREEN_700], legende=False,
                format_valeurs='0" %"')
    etiquette_point(ch.plots[0].series[0], len(d) - 1, f"{nombre(s[2022])} %", position=XL_LABEL_POSITION.LEFT)
    pic = K["pic"]
    chiffre(sl, 9.3, 2.3, 3.5, f"×{nombre(K['apres'] / K['avant'])}", "gain annuel moyen 2017–2022 rapporté à 2013–2017", couleur=VERT)
    chiffre(sl, 9.3, 3.75, 3.5, pp(pic.variation_pp), f"plus forte hausse annuelle ({int(pic.annee)})", couleur=rgb("#8A5A0E"))
    pen = S("Taux de pénétration Internet (Toutes technologies) (%)")
    chiffre(sl, 9.3, 5.2, 3.5, f"{nombre(pen[2019])} %", f"pénétration par abonnements en 2019, contre {nombre(s[2019])} % d'individus : "
            "multi-abonnements, mesures non substituables", couleur=INDIGO, taille_lib=11)
    pied(sl, "Banque mondiale, WDI (donnée UIT) ; séries sectorielles 2013–2019. Aucune valeur 2023. Lecture descriptive, sans causalité.", 4)
    notes(sl, "Variation = taux(année) − taux(année précédente). Accélération : variation > variation précédente + 0,1 pt. Aucune variable "
              "explicative n'est disponible : les phases ne sont pas interprétées causalement.")

    # ---------------------------------------------------------------- 5. Télécoms
    sl = prs.slides.add_slide(vierge)
    der = hhi.iloc[-1]
    entete(sl, 5, "Résultats sur le marché des télécommunications",
           f"Un duopole serré ; {pct(100 * S('T abonnés Internet mobiles (Haut débit)')[2019] / S('T abonnés Internet mobiles (Toutes technologies)')[2019], 0)} "
           "de l'Internet mobile en haut débit (2019)",
           f"Parts de marché en abonnés mobiles 2019 : Togocom {pct(der.Togocom)}, Moov {pct(der.Moov)} — HHI {entier(der.hhi)}.")
    ans = [str(a) for a in hhi.index]
    ch = graphe(sl, XL_CHART_TYPE.LINE_MARKERS, 0.5, 2.15, 5.9, 3.55, ans,
                {"Togocom": list(hhi.Togocom), "Moov": list(hhi.Moov)}, [TH.GREEN_700, TH.INDIGO], format_valeurs='0" %"')
    ch.value_axis.minimum_scale, ch.value_axis.maximum_scale = 40, 60
    texte(sl, 0.6, 5.72, 5.8, 0.3, "Parts de marché en abonnés mobiles (%)", taille=11, couleur=MUTED)
    tel = K["tel"]
    tm = tel[tel.famille == "Internet mobile — technologie"]
    cats = [f"{o} {a}" for o in ["Togocom", "Moov"] for a in (2013, 2019)]
    ser = {}
    for tech in ["2G (GPRS/EDGE)", "3G", "4G"]:
        v = []
        for o in ["Togocom", "Moov"]:
            for a in (2013, 2019):
                x = tm[(tm.groupe == o) & (tm.technologie == tech) & (tm.annee == a)].valeur
                v.append(float(x.iloc[0]) if len(x) else None)
        ser[tech] = v
    ch2 = graphe(sl, XL_CHART_TYPE.COLUMN_STACKED, 6.75, 2.15, 6.0, 3.55, cats, ser, TH.ORDINALE_VERTE, format_valeurs='0.0,," M"')
    ch2.plots[0].gap_width = 70
    texte(sl, 6.85, 5.72, 5.9, 0.3, "Abonnés Internet mobile par technologie (4G Moov 2019 absente de la source)", taille=11, couleur=MUTED)
    ca, inv, ftth = S("Chiffres d'Affaires"), S("Investissement"), S("FTTH")
    for i, (v, l) in enumerate([(f"{compact(ca[2019])} FCFA", "chiffre d'affaires 2019"),
                                (pct(100 * inv[2019] / ca[2019]), "taux d'investissement 2019"),
                                (entier(ftth[2019]), "abonnés fibre (FTTH) en 2019"),
                                (nombre(S("Télédensité mobile GSM")[2019]), "abonnements mobiles pour 100 hab. (2019)")]):
        x = 0.6 + i * 3.05
        texte(sl, x, 6.12, 2.9, 0.45, v, taille=20, gras=True, couleur=VERT)
        texte(sl, x, 6.55, 2.9, 0.35, l, taille=11, couleur=INK2)
    pied(sl, "séries sectorielles 2013–2019 (observationdata-mesqyx, -cxnvmoc). Togo Cellulaire → Togocom ; Atlantique Telecom → Moov.", 5)
    notes(sl, "HHI = somme des carrés des parts de marché ; avec deux opérateurs il ne peut descendre sous 5 000. Taux d'investissement = "
              "investissement ÷ CA. Périmètre du CA non précisé dans la source ; ARPU exclu (unité incohérente).")

    # ---------------------------------------------------------------- 6. Répartition territoriale
    sl = prs.slides.add_slide(vierge)
    reg = K["reg"].set_index("territoire").reindex(C.REGIONS)
    hi, lo = reg.hab_par_etab.idxmax(), reg.hab_par_etab.idxmin()
    kp = K["pref"].set_index("territoire")
    entete(sl, 6, "Répartition territoriale des services financiers",
           f"Offre formelle : 1 établissement pour {entier(reg.hab_par_etab[hi])} habitants en {hi}",
           f"Contre {entier(reg.hab_par_etab[lo])} en {lo}. La préfecture de Kpendjal ({entier(kp.population['Kpendjal'])} hab.) "
           "n'a aucun établissement de dépôt/crédit recensé.")
    image(sl, f_carte, 0.5, 2.15, h=4.75)
    texte(sl, 4.4, 2.1, 4.3, 0.3, "Habitants par établissement de dépôt/crédit", taille=12, gras=True)
    ch = graphe(sl, XL_CHART_TYPE.BAR_CLUSTERED, 4.3, 2.45, 4.4, 2.95, list(reg.index),
                {"Habitants par établissement": [round(v) for v in reg.hab_par_etab]}, [TH.TERRACOTTA], legende=False)
    ch.category_axis.reverse_order = True
    ch.plots[0].gap_width = 80
    masquer_axe(ch.value_axis)
    etiquettes(ch, [entier(v) for v in reg.hab_par_etab])
    part_etab = 100 * reg.etablissements["Maritime"] / reg.etablissements.sum()
    part_pop = 100 * reg.population["Maritime"] / reg.population.sum()
    boite(sl, 4.4, 5.55, 4.3, 1.25, fond=TEINTE)
    texte(sl, 4.6, 5.65, 3.9, 1.05, [[(f"{pct(part_etab, 0)} ", {"gras": True, "couleur": VERT, "taille": 20}),
                                      ("des établissements sont en région Maritime, ", {}),
                                      (f"qui compte {pct(part_pop, 0)} de la population.", {})]],
          taille=12.5, couleur=INK2, ancre=MSO_ANCHOR.MIDDLE)
    catv = K["fi"].categorie.value_counts()
    sam = K["fi"][K["fi"].jours_renseignes].ouvert_samedi.mean() * 100
    for i, (v, l) in enumerate([(entier(catv.get("Micro-finance", 0)), "points de micro-finance"),
                                (entier(catv.get("Banque", 0)), "agences bancaires"),
                                (entier(catv.get("Mutuelle", 0)), "mutuelles"),
                                (pct(sam, 0), "des établissements ouverts le samedi")]):
        y = 2.15 + i * 1.18
        texte(sl, 9.3, y, 3.4, 0.55, v, taille=28, gras=True, couleur=VERT)
        texte(sl, 9.3, y + 0.58, 3.4, 0.4, l, taille=12, couleur=INK2)
    pied(sl, src_pts + " · contours COD-AB OCHA (Défi 1).", 6)
    notes(sl, "Carte : habitants par établissement de dépôt/crédit par préfecture ; points noirs = établissements (coordonnées GPS). "
              "Dénominateur : population RGPH-5 2022 de la même préfecture ; Maritime inclut le Grand Lomé. Catégories et statuts : "
              "banques, micro-finance, mutuelles ; en activité ou statut non renseigné.")

    # ---------------------------------------------------------------- 7. Rôle du mobile money
    sl = prs.slides.add_slide(vierge)
    b = K["bandes"].set_index("bande")
    cant = K["cant"].statut_couverture.value_counts()
    entete(sl, 7, "Rôle du mobile money dans l'accès territorial",
           f"L'agent MM est le seul point de service financier pour {entier(mm.population.sum())} habitants",
           f"{len(mm)} communes ({pct(part_mm)} de la population) comptent des agents MM mais aucun établissement de dépôt/crédit recensé.")
    image(sl, f_mm, 0.5, 2.15, h=4.75)
    texte(sl, 4.4, 2.1, 4.5, 0.3, "Distance de chaque agent au premier établissement", taille=12, gras=True)
    ch = graphe(sl, XL_CHART_TYPE.COLUMN_CLUSTERED, 4.3, 2.5, 4.6, 3.1, list(b.index),
                {"Part des agents (%)": [round(v, 1) for v in b.part_pct]}, [TH.TERRACOTTA], legende=False)
    for i, pt in enumerate(ch.plots[0].series[0].points):
        pt.format.fill.solid()
        pt.format.fill.fore_color.rgb = rgb(TH.RAMPE_CHAUDE[3 + i])
    ch.plots[0].gap_width = 60
    masquer_axe(ch.value_axis)
    etiquettes(ch, [pct(v) for v in b.part_pct])
    texte(sl, 4.4, 5.7, 4.5, 0.5, f"Part des {entier(nat['agents'])} agents MM, distance à vol d'oiseau", taille=11, couleur=MUTED)
    stats = [(nombre(nat["agents_par_etab"], 0), "agents MM pour un établissement de dépôt/crédit", VERT),
             (pct(b.part_pct[["5–10 km", "10–20 km", "≥ 20 km"]].sum()),
              f"des agents à plus de {C.SEUIL_ELOIGNEMENT_KM} km du premier établissement", VERT),
             (f"{entier(cant.get(I.STATUT_MM_SEUL, 0))} / {entier(len(K['cant']))}", "cantons avec agents MM et sans établissement", ROUGE)]
    for i, (v, l, c) in enumerate(stats):
        y = 2.15 + i * 1.5
        texte(sl, 9.3, y, 3.4, 0.6, v, taille=30, gras=True, couleur=c)
        texte(sl, 9.3, y + 0.66, 3.4, 0.6, l, taille=12, couleur=INK2)
    pied(sl, src_pts + ". Distances : BallTree haversine, sans réseau routier ni établissements hors frontière.", 7)
    notes(sl, "Une commune « sans établissement » l'est dans les données fournies : l'absence réelle du service n'est pas démontrable. "
              "Cantons : comptages sans population (appariement non fiable).")

    # ---------------------------------------------------------------- 8. Territoires prioritaires
    sl = prs.slides.add_slide(vierge)
    top = K["pref"].sort_values("score", ascending=False)
    entete(sl, 8, "Territoires prioritaires et inégalités observées",
           f"{', '.join(top.territoire.iloc[:3])} et {top.territoire.iloc[3]} cumulent les déficits d'accès",
           "Rang centile de 4 indicateurs par préfecture (1 = moins bien desservie parmi les 39) ; texte = valeur observée.")
    image(sl, f_mat, 0.5, 2.15, w=7.7)
    top10 = mm.head(10)
    texte(sl, 8.65, 2.15, 4.1, 0.3, "Communes sans établissement les plus peuplées", taille=12, gras=True)
    ch = graphe(sl, XL_CHART_TYPE.BAR_CLUSTERED, 8.55, 2.5, 4.25, 3.95, [f"{r.territoire}" for r in top10.itertuples()],
                {"Population 2022": [int(v) for v in top10.population]}, [TH.CRITIQUE], legende=False, taille=10)
    ch.category_axis.reverse_order = True
    ch.plots[0].gap_width = 60
    masquer_axe(ch.value_axis)
    etiquettes(ch, [entier(v) for v in top10.population], taille=9.5)
    texte(sl, 8.65, 6.5, 4.1, 0.4, f"{len(mm)} communes au total, {entier(mm.population.sum())} habitants (RGPH-5 2022).",
          taille=11, couleur=MUTED)
    pied(sl, src_pts + ". Rang moyen : moyenne simple, sans pondération.", 8)
    notes(sl, "Indicateurs : habitants par agent, habitants par établissement (aucun = rang le plus défavorable), distance médiane "
              "agent → établissement, part des agents à plus de 5 km. Rang moyen = moyenne des 4 rangs centiles.")

    # ---------------------------------------------------------------- 9. Recommandations
    sl = prs.slides.add_slide(vierge)
    rp = K["reco_p"]
    rc = K["reco_c"]
    p1 = rc[rc.priorite == "Priorité 1"]
    entete(sl, 9, "Recommandations stratégiques ciblées", "Quatre profils de déficit, quatre réponses chiffrées",
           f"Chaque action est chiffrée par l'écart à la référence nationale : {entier(nat['hab_par_agent'])} habitants par agent MM, "
           f"{entier(nat['hab_par_etab'])} par établissement.")
    profils = [
        ("Aucun établissement, peu d'agents", rp[rp.territoire == "Kpendjal"].assign(territoire="Préfecture de Kpendjal")),
        ("Établissement présent mais lointain", p1[p1.criteres.str.contains("D")]),
        ("Agents nombreux, aucun établissement", rc[rc.criteres.str.contains("A") & ~rc.criteres.str.contains("B")]),
        ("Sous-densité d'agents en ville", rc[(rc.criteres == "B") & rc.prefecture.isin(C.PREFECTURES_GRAND_LOME)]),
    ]
    lignes = []
    for profil, d in profils:
        if d.empty:
            continue
        r = d.iloc[0]
        situ = (f"{entier(r.population)} hab. · {entier(r.agents)} agents · {entier(r.etablissements)} établ. · "
                f"distance médiane {km(r.dist_mediane_km)}")
        lignes.append([[(r.territoire, {"gras": True})], profil, situ,
                       _enchainer(r.action_chiffree), _enchainer(r.cible)])
    tableau(sl, 0.6, 2.2, 12.1, 3.6, ["Territoire", "Profil", "Situation observée", "Action chiffrée", "Cible"],
            lignes, [1.75, 1.85, 2.3, 3.9, 2.3], taille=10.5)
    boite(sl, 0.6, 5.95, 12.1, 0.9, fond=TEINTE)
    texte(sl, 0.85, 6.0, 11.7, 0.8, [[(f"Écart à combler en priorité 1 ({len(p1)} communes, {entier(p1.population.sum())} hab.) : ",
                                       {"gras": True, "couleur": VERT}),
                                      (f"{entier(p1.agents_manquants.sum())} agents MM de plus "
                                       f"(+{pct(100 * p1.agents_manquants.sum() / nat['agents'])} du réseau national) et au moins "
                                       f"{p1.criteres.str.contains('A').sum()} points de dépôt/crédit. Sur les {len(rc)} communes ciblées : "
                                       f"{entier(rc.agents_manquants.sum())} agents et {rc.criteres.str.contains('A').sum()} points formels.", {})]],
          taille=12, couleur=INK2, ancre=MSO_ANCHOR.MIDDLE)
    pied(sl, f"RGPH-5 2022 · PRISE 2021/22 · géoportail 01/2025. Liste complète ({len(rc)} communes, {len(rp)} préfectures) : "
             "notebook 05_priorisation_et_recommandations.", 9)
    notes(sl, f"Critères : A établissements = 0 et agents > 0 ; B habitants/agent > 2 × référence nationale ({entier(nat['hab_par_agent'])}) ; "
              "C distance médiane > 10 km ; D établissements > 0 et ≥ 50 % des agents à > 5 km. Agents à recruter = "
              "arrondi supérieur de (population ÷ référence nationale) − agents recensés ; « la moyenne nationale en donnerait N » = "
              f"arrondi supérieur de (population ÷ {entier(nat['hab_par_etab'])}). Ce sont des écarts mesurés, pas des prévisions : "
              "aucun coût ni effet économique n'est estimé.")

    # ---------------------------------------------------------------- 10. Réponse, limites et conclusion
    sl = prs.slides.add_slide(vierge)
    bandeau(sl)
    comp = K["comp"]
    g = comp["groupes"]
    sous_ref = int((mm.hab_par_agent > nat["hab_par_agent"]).sum())
    tele = S("Télédensité mobile GSM")
    ag = K["ag"]
    deux_op = 100 * (ag.sert_togocom & ag.sert_moov).mean()
    entete(sl, 10, "Réponse à la problématique, limites et conclusion",
           "Le mobile money complète l'offre formelle plus qu'il ne la remplace",
           f"Il est le seul accès pour {entier(mm.population.sum())} habitants, mais y est deux fois moins dense qu'ailleurs.")
    texte(sl, 0.6, 2.2, 6.3, 0.3, "Agents MM pour 10 000 hab., selon la densité d'établissements de la commune", taille=12, gras=True)
    cats = [f"{n.replace('Densité ', '').capitalize()} ({t})" for n, t in zip(g.groupe, g.territoires)]
    ch = graphe(sl, XL_CHART_TYPE.COLUMN_CLUSTERED, 0.5, 2.5, 6.4, 2.3, cats,
                {"Agents pour 10 000 hab.": [round(v, 1) for v in g.agents_10k]}, [TH.GREEN_700], legende=False)
    for i, pt in enumerate(ch.plots[0].series[0].points):
        pt.format.fill.solid()
        pt.format.fill.fore_color.rgb = ROUGE if i == 0 else rgb(TH.RAMPE_VERTE[1 + i])
    ch.plots[0].gap_width = 55
    masquer_axe(ch.value_axis)
    etiquettes(ch, [nombre(v) for v in g.agents_10k])
    texte(sl, 0.6, 4.85, 6.3, 0.5, f"Entre parenthèses : nombre de communes. Corrélation de rang entre les deux densités : "
          f"ρ = {nombre(comp['rho'], 2)} ({comp['n']} communes), {nombre(comp['rho_hors_gl'], 2)} hors Grand Lomé.", taille=10.5, couleur=MUTED)
    p1c = K["reco_c"][K["reco_c"].priorite == "Priorité 1"]
    concl = [
        ("1", [("Là où il est seul, il compense : ", {"gras": True}),
               (f"{len(mm)} communes ({entier(mm.population.sum())} hab.) n'ont que l'agent MM comme point d'accès financier.", {})]),
        ("2", [("Mais faiblement : ", {"gras": True}),
               (f"{nombre(comp['dens_sans'])} agents pour 10 000 hab. contre {nombre(comp['dens_avec'])} ailleurs ; "
                f"{sous_ref} de ces {len(mm)} communes sont sous la référence nationale.", {})]),
        ("3", [("Le socle dépasse Internet : ", {"gras": True}),
               (f"{nombre(tele[2019])} abonnements mobiles pour 100 hab. contre {nombre(s[2019])} % d'internautes (2019) ; "
                f"{pct(deux_op, 0)} des agents servent les deux opérateurs.", {})]),
        ("4", [("L'accès reste fragile ", {"gras": True}),
               (f"dans {len(p1c)} communes (" + ", ".join(f"{r} {n}" for r, n in p1c.region.value_counts().items())
                + f") : écart de {entier(p1c.agents_manquants.sum())} agents et {p1c.criteres.str.contains('A').sum()} points formels.", {})]),
    ]
    for i, (n, runs) in enumerate(concl):
        y = 2.2 + i * 0.8
        pastille(sl, 7.3, y, 0.42, VERT_F, n, taille=12)
        texte(sl, 7.9, y, 4.85, 0.78, [runs], taille=12.5, couleur=INK)
    boite(sl, 0.6, 5.45, 12.1, 1.2, fond=rgb("#FBF4E6"), rayon=0.05, ligne=rgb("#EEDDBA"))
    texte(sl, 0.85, 5.55, 3, 0.3, "Limites", taille=13, gras=True, couleur=rgb("#8A5A0E"))
    lim = ["Photographie 2021/22 : pas d'évolution des points de service.",
           "Ni transactions ni comptes : l'usage réel du MM n'est pas mesuré.",
           "Internet national uniquement ; séries télécoms arrêtées en 2019.",
           "Absence dans les données ≠ absence réelle ; corrélation ≠ causalité."]
    for j in range(2):
        texte(sl, 0.85 + j * 5.95, 5.9, 5.7, 0.9, [[("—  ", {"couleur": OR, "gras": True}), (l, {})] for l in lim[2 * j:2 * j + 2]],
              taille=11.5, couleur=INK, espace_apres=4)
    pied(sl, "ensemble des fichiers de data/ ; méthode : methodologie_et_limites.md et notebooks/. Tableau de bord : diapositive 11.", 10)
    notes(sl, "Communes équipées réparties en terciles d'établissements pour 100 000 hab. ; densité d'agents = agents ÷ population du "
              "groupe × 10 000. ρ = corrélation de Spearman entre agents pour 10 000 hab. et établissements pour 100 000 hab. ; "
              "hors Grand Lomé = sans les préfectures du Golfe et d'Agoè-Nyivé. Télédensité = abonnements (et non personnes), "
              "multi-SIM possible. Lecture descriptive : les données ne permettent aucune conclusion causale.")

    # ---------------------------------------------------------------- 11. Outils livrés
    sl = prs.slides.add_slide(vierge)
    entete(sl, 11, "Outils livrés", "Un tableau de bord au gabarit du géoportail, cinq notebooks reproductibles",
           "Les mêmes fonctions calculent la page, les notebooks et ce rapport : les chiffres sont identiques.")
    capture = C.ROOT / "captures" / "page_1440.png"
    image(sl, capture, 0.6, 2.15, w=6.85)
    texte(sl, 0.6, 6.5, 6.85, 0.45, "Page unique (1440 px) : indicateurs et top 10 des communes prioritaires, usage d'Internet, "
          "distance aux établissements, carte ; filtres région, préfecture, opérateur.", taille=10, couleur=MUTED)
    texte(sl, 7.9, 2.2, 4.8, 0.3, "Tableau de bord (Python, Dash, Plotly)", taille=13, gras=True)
    texte(sl, 7.9, 2.55, 4.8, 1.4, [[("—  ", {"couleur": VERT, "gras": True}), (l, {})] for l in [
        "Charte du géoportail : carte titre, bouton « Détails », indicateurs pastel, plein écran.",
        "Note « Détails » : contexte, indicateurs, sources, constats, recommandations, méthode.",
        "Mise en ligne : image Docker (gunicorn, port 8050) ; intégration ?header=false."]],
        taille=11, couleur=INK, espace_apres=4)
    texte(sl, 7.9, 4.1, 4.8, 0.3, "Notebooks Jupyter exécutés (notebooks/)", taille=13, gras=True)
    nbs = [("01", "Inventaire et qualité"), ("02", "Nettoyage et préparation"), ("03", "Indicateurs"),
           ("04", "Analyses et résultats"), ("05", "Priorisation et recommandations")]
    for i, (n, lib) in enumerate(nbs):
        y = 4.5 + i * 0.42
        pastille(sl, 7.9, y, 0.32, VERT_F, n, taille=9)
        texte(sl, 8.35, y, 4.3, 0.32, lib, taille=11.5, couleur=INK, ancre=MSO_ANCHOR.MIDDLE)
    pied(sl, "tableau de bord (python app.py ou image Docker) ; notebooks/ et notebooks/html/ ; README.md.", 11)
    notes(sl, "Chaque notebook appelle les fonctions de src/ (pipeline, indicateurs, recommandations) et se termine par une "
              "vérification : ses chiffres sont comparés à ceux du tableau de bord. Le notebook 02 rejoue le pipeline complet "
              "et vérifie que les tables reproduites sont identiques à celles utilisées par la page.")

    C.OUTPUTS_DIR.mkdir(exist_ok=True)
    prs.save(SORTIE)
    return SORTIE


if __name__ == "__main__":
    print(construire())
