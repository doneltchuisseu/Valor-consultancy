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


# Pages modifiables : nom du fichier de contenu -> fonction de publication
PAGES = {
    'formations': publier_formations,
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
