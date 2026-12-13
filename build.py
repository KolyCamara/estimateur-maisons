"""Génère le site dans dist/ à partir de results.json (bibliothèque standard seule).

Utilisation : python build.py
"""
import json
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DIST = ROOT / "dist"
PAGES = [("index.html", "Estimer"), ("analyse.html", "Analyse"), ("methode.html", "Méthode"), ("apropos.html", "Projet"), ("faq.html", "FAQ"), ("contact.html", "Contact")]
QUALITY = {5: "Moyenne", 6: "Assez bonne", 7: "Bonne", 8: "Très bonne"}
GARAGE = {0: "Aucun", 1: "1 voiture", 2: "2 voitures"}
FIELDS = [("s", "surface", "Surface habitable", lambda v: f"{v} m²"),
          ("q", "qualite", "Qualité de construction", QUALITY.get),
          ("y", "annee", "Année de construction", str),
          ("g", "garage", "Garage", GARAGE.get)]
DEFAULTS = {"s": 1, "q": 1, "y": 1, "g": 1}  # position cochée au chargement


def num(value) -> str:
    return f"{value:,.0f}".replace(",", " ")


def usd(value) -> str:
    return num(value) + " $"


def layout(current: str, title: str, description: str, body: str) -> str:
    nav = "".join(f'<a href="{href}"{" aria-current=page" if href == current else ""}>{label}</a>'
                  for href, label in PAGES)
    return f"""<!doctype html>
<html lang="fr">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<meta name="description" content="{description}">
<meta property="og:title" content="{title}">
<meta property="og:description" content="{description}">
<meta property="og:type" content="website">
<meta name="theme-color" content="#1f6f5c">
<meta name="robots" content="index,follow">
<link rel="icon" href="assets/favicon.svg" type="image/svg+xml">
<link rel="stylesheet" href="assets/style.css">
<script src="assets/app.js" defer></script>
</head>
<body>
<header><div class="wrap bar"><a class="brand" href="index.html">Estimateur <b>Ames</b></a><nav>{nav}</nav></div></header>
<main class="wrap">
{body}
</main>
<footer><div class="wrap"><p>Projet pédagogique de Koly Camara ·
<a href="https://github.com/KolyCamara">GitHub</a> · Données : D. De Cock,
<cite>Ames, Iowa Housing Data</cite>, Journal of Statistics Education, 2011.</p>
<nav aria-label="Informations"><a href="apropos.html">À propos</a><a href="faq.html">FAQ</a><a href="contact.html">Contact</a><a href="confidentialite.html">Confidentialité</a><a href="conditions.html">Conditions</a></nav></div></footer>
</body>
</html>
"""


def estimator(r: dict) -> str:
    groups, sizes = [], {}
    for key, name, label, fmt in FIELDS:
        values = r["choix"][name]
        sizes[key] = values
        radios = "".join(
            f'<input type="radio" name="{key}" id="{key}{i}"{" checked" if i == DEFAULTS[key] else ""}>'
            f'<label for="{key}{i}">{fmt(v)}</label>' for i, v in enumerate(values))
        groups.append(f'<fieldset><legend>{label}</legend><div class="choices">{radios}</div></fieldset>')

    cards, rules = [], []
    for case in r["grille"]:
        ids = {key: f"{key}{sizes[key].index(case[key])}" for key, *_ in FIELDS}
        cid = "r-" + "".join(ids.values())
        n = case["comparables"]
        warn = (f'<p class="few">Peu de ventes comparables ({n}) : estimation à prendre avec prudence.</p>'
                if n < 10 else f'<p class="many">{n} ventes comparables dans les données.</p>')
        cards.append(f'<div class="result" id="{cid}"><p class="price">{usd(case["prix"])}</p>'
                     f'<p>Fourchette à 80 % : <strong>{usd(case["bas"])} – {usd(case["haut"])}</strong></p>{warn}</div>')
        case_data = {"surface": ids["s"], "qualite": ids["q"], "annee": ids["y"], "garage": ids["g"]}
        cards[-1] = cards[-1].replace(f'id="{cid}"', f'id="{cid}" data-case=\'{json.dumps(case_data)}\'')

    return f"""<div class="estimator" id="estimateur" data-estimator>
<div>{"".join(groups)}</div>
<section class="output" aria-live="polite"><h2>Prix estimé</h2><p class="small">Modifiez les critères : le résultat se met à jour automatiquement.</p>
<p class="nosupport">Votre navigateur est trop ancien pour l’estimateur. Mettez-le à jour.</p>
<div class="results">{"".join(cards)}</div>
<p class="small">Marché d’Ames (Iowa, États-Unis), ventes {r["donnees"]["annees"][0]}–{r["donnees"]["annees"][1]}.
Ce n’est ni un prix actuel ni un prix au Maroc.</p>
</section>
</div>"""


def stat(value: str, label: str) -> str:
    return f'<div class="stat"><b>{value}</b><span>{label}</span></div>'


def chart(name: str, title: str, alt: str, text: str) -> str:
    return (f'<section><h2>{title}</h2><p>{text}</p>'
            f'<figure><img src="assets/charts/{name}.svg" alt="{alt}" loading="lazy"></figure></section>')


def pages(r: dict) -> dict:
    d, models = r["donnees"], r["modeles"]
    form, simple, multi = models[4], models[1], models[2]
    home = f"""<section class="hero"><p class="eyebrow">ESTIMATEUR PÉDAGOGIQUE · AMES, IOWA</p><h1>Comprendre le prix d’une maison.</h1>
<p class="lead">Explorez l’effet de quelques caractéristiques sur une estimation construite à partir de ventes historiques.</p>
<div class="hero-meta"><span><b>{num(d["utilisees"])}</b> ventes analysées</span><span><b>{d["annees"][0]}–{d["annees"][1]}</b> période observée</span></div></section>
<div class="section-heading"><div><p class="eyebrow">OUTIL INTERACTIF</p><h2>Estimez un exemple</h2></div><a class="text-link" href="methode.html">Comment ça marche ? <span aria-hidden="true">→</span></a></div>
<p class="notice"><span aria-hidden="true">ⓘ</span> Démonstration sur des données anciennes d’Ames, Iowa. Ce résultat n’est pas valable pour le marché actuel ni pour le Maroc.</p>
{estimator(r)}
<div class="section-heading"><div><p class="eyebrow">LES DONNÉES EN BREF</p><h2>Un modèle, des limites claires</h2></div><a class="text-link" href="analyse.html">Voir l’analyse <span aria-hidden="true">→</span></a></div><div class="stats">
{stat(num(d["utilisees"]), "ventes analysées")}
{stat(usd(r["mediane"]), "prix médian")}
{stat(usd(form["mae"]), "erreur absolue moyenne du formulaire")}
{stat(f'{form["r2"]:.2f}'.replace(".", ","), "R² sur des ventes jamais vues")}
</div>"""

    analysis = f"""<h1>Ce que disent les données</h1>
<p class="lead">Quatre graphiques produits avec Python.</p>
{chart("distribution", "Répartition des prix", "Histogramme des prix de vente, étalé vers les prix élevés",
       f"La moitié des maisons se vendent moins de {usd(r['mediane'])}. Quelques ventes très chères étirent la distribution vers la droite.")}
{chart("surface", "Surface et prix", "Nuage de points : le prix augmente avec la surface et se disperse",
       "Le prix monte avec la surface, mais la dispersion grandit aussi : la surface seule n’explique pas tout.")}
{chart("quartiers", "Prix médian par quartier", "Barres horizontales du prix médian par quartier",
       "L’emplacement compte beaucoup. Le nombre de ventes figure entre parenthèses. Le quartier n’est pas utilisé par les modèles actuels : c’est une piste d’amélioration.")}
{chart("predictions", "Prix réels et estimés", "Nuage des prix estimés contre les prix réels, proche de la diagonale",
       "Chaque point est une maison du jeu de test, avec le modèle du formulaire. Plus il est proche de la diagonale, meilleure est l’estimation.")}"""

    rows = "".join(f'<tr><th scope="row">{m["nom"]}</th><td>{usd(m["cv_mae"])}</td><td>{usd(m["mae"])}</td>'
                   f'<td>{usd(m["rmse"])}</td><td>{m["r2"]:.3f}</td></tr>'.replace("0.", "0,")
                   for m in models)
    method = f"""<h1>Méthode et limites</h1>
<h2>Préparation des données</h2>
<ul>
<li>{num(d["total"])} ventes dans le fichier d’origine.</li>
<li>{num(d["non_normales"])} écartées : ventes non « normales » (saisies, ventes en famille, ventes partielles…).</li>
<li>{num(d["trop_grandes"])} écartée : plus de 4 000 pieds carrés, comme le recommande l’auteur.</li>
<li>{num(d["utilisees"])} conservées : {num(r["train"])} pour l’entraînement, {num(r["test"])} pour le test (graine 42).</li>
</ul>
<h2>Comparaison des modèles</h2>
<div class="scroll"><table><thead><tr><th>Modèle</th><th>MAE, validation croisée</th><th>MAE, test</th><th>RMSE, test</th><th>R², test</th></tr></thead>
<tbody>{rows}</tbody></table></div>
<p>Passer de la surface seule à sept variables fait baisser l’erreur moyenne de {usd(simple["mae"])} à {usd(multi["mae"])}.
La version logarithmique a une erreur moyenne plus faible, mais un RMSE plus élevé : elle se trompe davantage sur certaines maisons.</p>
<p>Le formulaire utilise un modèle à quatre variables (surface, qualité, année, garage) pour rester simple.</p>
<h2>Fourchette indicative</h2>
<p>Les bornes sont calculées à partir des erreurs relatives observées en validation croisée sur les données d’entraînement. Elles ne constituent pas une garantie statistique. Sur le jeu de test aléatoire, {r["couverture"] * 100:.0f} % des prix réels se situaient dans la fourchette ; ce contrôle porte sur la même période ({d["annees"][0]}–{d["annees"][1]}), et non sur des ventes futures.</p>
<p>Pour le modèle du formulaire, l’erreur absolue moyenne est d’environ {usd(form["mae"])} sur ce jeu de test. L’écart réel peut être nettement supérieur pour une maison donnée.</p>
<h2>Limites</h2>
<ul>
<li>Une seule ville américaine, des ventes de {d["annees"][0]} à {d["annees"][1]} : rien n’est transposable au Maroc ou à aujourd’hui. Les prix sont des dollars historiques, sans correction de l’inflation.</li>
<li>Le quartier et l’état de la maison ne sont pas pris en compte par le formulaire.</li>
<li>La qualité est une note attribuée par un évaluateur, difficile à estimer soi-même.</li>
<li>Certaines combinaisons du formulaire sont rares ; le site le signale.</li>
</ul>"""
    about = f"""<h1>À propos du projet</h1><p class="lead">Un projet pédagogique pour explorer la prédiction des prix immobiliers à partir de données ouvertes.</p>
<section class="panel"><h2>Ce que fait cet estimateur</h2><p>Il illustre un modèle de régression entraîné sur {num(d['utilisees'])} ventes à Ames, dans l’Iowa, entre {d['annees'][0]} et {d['annees'][1]}. Il permet de comprendre comment la surface, la qualité, l’année de construction et le garage influencent une estimation.</p><p>Ce n’est pas un service d’agence immobilière, une expertise ni une estimation pour une transaction réelle. Les montants historiques en dollars ne représentent pas les prix actuels.</p><p>Le site est généré en pages statiques. Aucune information saisie n’est envoyée : les choix agissent uniquement dans le navigateur.</p></section>
<p><a href="methode.html">Lire la méthode et ses limites</a> · <a href="analyse.html">Explorer les graphiques</a> · <a href="contact.html">Contacter le responsable du projet</a></p>"""
    faq = """<h1>Questions fréquentes</h1><section class="panel"><h2>Est-ce une estimation immobilière professionnelle ?</h2><p>Non. C’est une démonstration pédagogique de modélisation statistique, sans valeur d’expertise ni garantie de prix.</p><h2>Le prix affiché convient-il au Maroc ou à Ames aujourd’hui ?</h2><p>Non. Le modèle repose sur des ventes à Ames, Iowa, de 2006 à 2010. Il n’est pas actualisé et ne doit pas être transposé à un autre marché.</p><h2>Que signifie la fourchette ?</h2><p>C’est un repère construit à partir des erreurs observées sur les données. Elle ne garantit pas que le prix réel s’y trouve.</p><h2>Pourquoi certains choix sont-ils signalés comme rares ?</h2><p>Le jeu de données contient peu de ventes comparables pour certaines combinaisons. L’estimation correspondante est donc moins étayée.</p><h2>Les données du formulaire sont-elles enregistrées ?</h2><p>Non. Le formulaire est calculé par des règles CSS dans votre navigateur et ne transmet aucune valeur.</p><h2>Comment poser une question ou signaler une erreur ?</h2><p>Écrivez au responsable du projet via <a href="https://github.com/KolyCamara">son profil GitHub</a>.</p></section>"""
    contact = """<h1>Contact</h1><p class="lead">Une question sur le code, les données ou une erreur sur le site ?</p><section class="panel"><h2>Responsable du projet</h2><p>Ce site est un projet pédagogique personnel. Pour signaler un problème ou proposer une amélioration, vous pouvez ouvrir une discussion sur le <a href="https://github.com/KolyCamara/estimateur-maisons">dépôt GitHub du projet</a> ou consulter le <a href="https://github.com/KolyCamara">profil GitHub</a>.</p><p>Aucune adresse e-mail de contact n’étant publiée pour ce projet, aucun formulaire fictif n’est proposé.</p></section>"""
    privacy = """<h1>Confidentialité</h1><p class="lead">Informations sur les données utilisées par ce site statique.</p><section class="panel"><h2>Choix de l’estimateur</h2><p>Les choix sont traités localement par votre navigateur et ne sont pas transmis au responsable du projet.</p><h2>Mesure d’audience</h2><p>Aucun outil Google Analytics ni traceur publicitaire n’est configuré dans le code du site.</p><h2>Hébergement</h2><p>Si le site est publié sur un service d’hébergement, ce fournisseur peut traiter des journaux techniques selon ses propres conditions. Consultez sa documentation pour en savoir plus.</p><h2>Contact relatif à la vie privée</h2><p>Pour toute question, contactez le responsable via <a href="https://github.com/KolyCamara">GitHub</a>.</p></section>"""
    terms = """<h1>Conditions d’utilisation</h1><p class="lead">Cadre d’utilisation de cet outil pédagogique.</p><section class="panel"><h2>Usage informatif</h2><p>Le site présente une expérience de modélisation sur des données historiques. Les estimations sont indicatives et ne constituent ni une expertise, ni une offre, ni un conseil immobilier ou financier.</p><h2>Limites des résultats</h2><p>Aucune garantie n’est donnée quant à l’exactitude, à l’actualité ou à l’adéquation des résultats pour une décision. N’utilisez pas ces chiffres pour fixer un prix ou conclure une transaction.</p><h2>Données et attribution</h2><p>Le jeu Ames Housing est attribué à Dean De Cock (2011). Les détails figurent dans la page <a href="methode.html">Méthode</a> et dans le dépôt du projet.</p></section>"""
    return {"index.html": ("Estimateur de prix de maisons — Ames", "Explorez un modèle pédagogique de prix immobiliers fondé sur des ventes historiques à Ames, Iowa. Résultats indicatifs.", home),
            "analyse.html": ("Analyse des ventes — Ames", "Prix, surfaces et quartiers en graphiques.", analysis),
            "methode.html": ("Méthode et limites — Ames", "Données, modèles, résultats et limites.", method),
            "apropos.html": ("À propos du projet — Estimateur Ames", "Présentation du projet pédagogique et du modèle Ames Housing.", about),
            "faq.html": ("FAQ — Estimateur Ames", "Réponses sur les estimations, les données historiques et la confidentialité.", faq),
            "contact.html": ("Contact — Estimateur Ames", "Contacter le responsable du projet Estimateur Ames.", contact),
            "confidentialite.html": ("Confidentialité — Estimateur Ames", "Comment le site statique traite les choix et les données.", privacy),
            "conditions.html": ("Conditions d’utilisation — Estimateur Ames", "Conditions et limites d’utilisation de cet outil pédagogique.", terms)}


def build() -> None:
    results = json.loads((ROOT / "results.json").read_text(encoding="utf-8"))
    if DIST.exists():
        shutil.rmtree(DIST)
    shutil.copytree(ROOT / "assets", DIST / "assets")
    for name, (title, description, body) in pages(results).items():
        (DIST / name).write_text(layout(name, title, description, body), encoding="utf-8")
    (DIST / "404.html").write_text(layout("404.html", "Page introuvable — Estimateur Ames", "La page recherchée n’existe pas.",
        '<h1>Cette page est introuvable</h1><p class="lead">Le lien est peut-être incorrect ou la page a été déplacée.</p><a class="button" href="index.html">Retourner à l’estimateur</a>'), encoding="utf-8")
    (DIST / "robots.txt").write_text("User-agent: *\nAllow: /\nSitemap: /sitemap.xml\n", encoding="utf-8")
    (DIST / "sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + "".join(f"  <url><loc>https://estimateur-maisons.vercel.app/{name}</loc></url>\n" for name in pages(results)) + "</urlset>\n", encoding="utf-8")
    print(f"Site généré dans {DIST}")


if __name__ == "__main__":
    build()
