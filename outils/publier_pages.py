#!/usr/bin/env python3
"""Remplit les pages du site à partir des fichiers de contenu modifiables.

Chaque page modifiable a :
  - un fichier de contenu  contenu/pages/<page>.yml   (modifié dans Pages CMS) ;
  - une page HTML          docs/<page>.html           avec des repères :
        <!--vca:nom-->texte<!--/vca:nom-->          texte simple (les retours à la ligne deviennent <br>)
        <!--vca:formations-->...<!--/vca:formations--> liste de cartes générée

Usage : python3 outils/publier_pages.py   (depuis la racine du dépôt)
"""
import html
import os
import re
import sys
import urllib.parse

import yaml

RACINE = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
DOSSIER_CONTENU = os.path.join(RACINE, 'contenu', 'pages')
DOSSIER_SITE = os.path.join(RACINE, 'docs')


def texte_html(valeur):
    """Texte simple -> HTML : échappement, retours à la ligne en <br>."""
    return html.escape(str(valeur or ''), quote=True).replace('\n', '<br>')


def remplacer_repere(page, nom, contenu):
    motif = re.compile(rf'<!--vca:{nom}-->.*?<!--/vca:{nom}-->', re.S)
    n = len(motif.findall(page))
    if n != 1:
        raise RuntimeError(f"repère « {nom} » trouvé {n} fois (attendu : 1)")
    return motif.sub(lambda _m: f'<!--vca:{nom}-->{contenu}<!--/vca:{nom}-->', page)


def carte_formation(f):
    titre = str(f.get('titre', '')).strip()
    image = str(f.get('image', '')).strip()
    objet = urllib.parse.quote(f'Formation : {titre}', safe='')
    return (
        f'<div class="fc item"><div class="fcbg" style="background-image:url({image})"></div>'
        f'<div class="fcin"><h3>{html.escape(titre, quote=True)}</h3><p></p><span class="plus">+</span>'
        f'<a class="btn sm" href="mailto:info@valorconsultancyafrica.com?subject={objet}">En savoir plus</a>'
        '</div></div>'
    )


def publier_formations(donnees):
    chemin = os.path.join(DOSSIER_SITE, 'formations.html')
    with open(chemin, encoding='utf-8') as f:
        page = f.read()

    for nom in ('hero_titre', 'hero_texte', 'offre_surtitre', 'offre_titre', 'offre_texte',
                'bas_titre', 'bas_texte'):
        page = remplacer_repere(page, nom, texte_html(donnees.get(nom)))

    image = str(donnees.get('hero_image', '')).strip()
    page, n = re.subn(r'(<section class="fhero" style="background-image:url\()[^)]*(\))',
                      lambda m: m.group(1) + image + m.group(2), page)
    if n != 1:
        raise RuntimeError("image d'en-tête introuvable")

    cartes = ''.join(carte_formation(f) for f in (donnees.get('formations') or []))
    page = remplacer_repere(page, 'formations', cartes)

    with open(chemin, 'w', encoding='utf-8') as f:
        f.write(page)
    return chemin


def corps_html(valeur):
    """Texte riche -> HTML. Si le texte contient déjà du HTML, il est gardé tel quel."""
    valeur = str(valeur or '').strip()
    if re.search(r'<[a-zA-Z][^>]*>', valeur):
        return valeur
    import markdown
    return markdown.markdown(valeur, extensions=['extra'])


def publier_a_propos(donnees):
    chemin = os.path.join(DOSSIER_SITE, 'a-propos.html')
    with open(chemin, encoding='utf-8') as f:
        page = f.read()
    page = remplacer_repere(page, 'titre', texte_html(donnees.get('titre')))
    page = remplacer_repere(page, 'texte', corps_html(donnees.get('texte')))
    galerie = ''
    for photo in donnees.get('photos') or []:
        src = html.escape(str(photo.get('image', '')).strip(), quote=True)
        if src:
            galerie += (f'<a href="{src}" target="_blank" rel="noopener">'
                        f'<img src="{src}" alt="" loading="lazy"></a>')
    page = remplacer_repere(page, 'photos', f'<div class="gal">{galerie}</div>')
    with open(chemin, 'w', encoding='utf-8') as f:
        f.write(page)
    return chemin


def carte_service(c):
    lien = html.escape(str(c.get('lien', '')).strip(), quote=True)
    image = html.escape(str(c.get('image', '')).strip(), quote=True)
    classe = 'scimg fit' if c.get('ajuster') else 'scimg'
    return (
        f'<a class="sc item" href="{lien}"><div class="{classe}">'
        f'<img src="{image}" alt="" loading="lazy" onerror="this.parentNode.classList.add(\'noimg\')"></div>'
        f'<h3>{html.escape(str(c.get("titre", "")).strip(), quote=True)}</h3>'
        f'<p>{html.escape(str(c.get("texte", "")).strip(), quote=True)}</p>'
        '<span class="more">En savoir plus <i class="sq2">→</i></span></a>'
    )


def publier_services(donnees):
    chemin = os.path.join(DOSSIER_SITE, 'services.html')
    with open(chemin, encoding='utf-8') as f:
        page = f.read()
    page = remplacer_repere(page, 'surtitre', texte_html(donnees.get('surtitre')))
    page = remplacer_repere(page, 'titre', texte_html(donnees.get('titre')))
    page = remplacer_repere(page, 'texte', texte_html(donnees.get('texte')))
    cartes = ''.join(carte_service(c) for c in (donnees.get('cartes') or []))
    page = remplacer_repere(page, 'cartes', cartes)
    with open(chemin, 'w', encoding='utf-8') as f:
        f.write(page)
    return chemin


def publier_nous_rejoindre(donnees):
    chemin = os.path.join(DOSSIER_SITE, 'nous-rejoindre.html')
    with open(chemin, encoding='utf-8') as f:
        page = f.read()
    photo = html.escape(str(donnees.get('photo', '')).strip(), quote=True)
    morceaux = [
        f'<h3 data-wow-delay="ms">{texte_html(donnees.get("titre"))}</h3>',
        f'<p>{texte_html(donnees.get("texte"))}</p>',
    ]
    if photo:
        morceaux.append(f'<p><img src="{photo}" alt="recrutement" loading="lazy" style="max-width:100%;height:auto"></p>')
    for o in donnees.get('offres') or []:
        lien = html.escape(str(o.get('lien', '')).strip(), quote=True)
        morceaux.append(f'<h3><a href="{lien}">{texte_html(o.get("titre"))}</a></h3>')
        if str(o.get('texte', '')).strip():
            morceaux.append(f'<p>{texte_html(o.get("texte"))}</p>')
    morceaux.append('<p><a class="btn" href="mailto:info@valorconsultancyafrica.com?subject=Candidature">Envoyer ma candidature</a></p>')
    page = remplacer_repere(page, 'contenu', ''.join(morceaux))
    with open(chemin, 'w', encoding='utf-8') as f:
        f.write(page)
    return chemin


# Pages modifiables : nom du fichier de contenu -> fonction de publication
PAGES = {
    'formations': publier_formations,
    'a-propos': publier_a_propos,
    'services': publier_services,
    'nous-rejoindre': publier_nous_rejoindre,
}


def main():
    for nom, publier in PAGES.items():
        chemin = os.path.join(DOSSIER_CONTENU, f'{nom}.yml')
        if not os.path.exists(chemin):
            print(f'ignoré : {nom} (fichier de contenu absent)')
            continue
        with open(chemin, encoding='utf-8') as f:
            donnees = yaml.safe_load(f) or {}
        sortie = publier(donnees)
        print(f'page mise à jour : {os.path.relpath(sortie, RACINE)}')
    return 0


if __name__ == '__main__':
    sys.exit(main())
