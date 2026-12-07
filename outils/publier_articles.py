#!/usr/bin/env python3
"""Publie les articles saisis dans contenu/articles/ sur le site (dossier docs/).

Pour chaque fichier contenu/articles/AAAA-MM-JJ-titre.md :
  - crée la page docs/actualites/AAAA-MM-JJ-titre.html ;
  - ajoute l'article à la liste de docs/actualites.html (triée par date).
Les pages d'articles générées précédemment et supprimées du dossier contenu/
sont retirées. Les anciens articles (identifiants numériques) ne sont pas touchés.

Usage : python3 outils/publier_articles.py  (depuis la racine du dépôt)
"""
import glob
import html
import json
import os
import re
import sys
import urllib.parse

import markdown
import yaml

RACINE = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
DOSSIER_ARTICLES = os.path.join(RACINE, 'contenu', 'articles')
DOSSIER_ACTU = os.path.join(RACINE, 'docs', 'actualites')
PAGE_LISTE = os.path.join(RACINE, 'docs', 'actualites.html')
GABARIT = os.path.join(RACINE, 'outils', 'gabarit')

MOIS = ['janvier', 'février', 'mars', 'avril', 'mai', 'juin', 'juillet',
        'août', 'septembre', 'octobre', 'novembre', 'décembre']
MOTIF_DATE_FICHIER = re.compile(r'^\d{4}-\d{2}-\d{2}-')
MOTIF_YOUTUBE = re.compile(r'(?:v=|youtu\.be/|embed/)([A-Za-z0-9_-]{11})')


def lire_gabarit(nom):
    with open(os.path.join(GABARIT, nom), encoding='utf-8') as f:
        return f.read()


def texte_brut(s, n=0):
    s = re.sub(r'<[^>]+>', ' ', s)
    s = re.sub(r'\s+', ' ', html.unescape(s)).strip()
    if n and len(s) > n:
        return s[:n].rsplit(' ', 1)[0] + '…'
    return s


def lire_article(chemin):
    with open(chemin, encoding='utf-8') as f:
        texte = f.read()
    m = re.match(r'^---\s*\n(.*?)\n---\s*\n?(.*)$', texte, flags=re.S)
    if not m:
        raise ValueError(f'{chemin} : en-tête (---) introuvable')
    meta = yaml.safe_load(m.group(1)) or {}
    corps = m.group(2).strip()
    if not meta.get('title'):
        raise ValueError(f'{chemin} : le titre est obligatoire')
    if not meta.get('date'):
        raise ValueError(f'{chemin} : la date est obligatoire')
    meta['date'] = str(meta['date'])[:10]
    meta['publie'] = meta.get('publie', True) is not False
    meta['corps'] = corps
    meta['nom'] = os.path.splitext(os.path.basename(chemin))[0]
    return meta


def corps_en_html(corps):
    if not corps:
        return ''
    if re.search(r'<(p|div|h[1-6]|ul|ol|img|iframe|br)\b', corps, re.I):
        return corps
    return markdown.markdown(corps, extensions=['extra'])


def bloc_video(lien):
    """Intègre une vidéo YouTube ; pour Facebook ou autre lien, affiche un bouton."""
    if not lien:
        return ''
    m = MOTIF_YOUTUBE.search(lien)
    if m:
        return ('<div class="vid"><iframe src="https://www.youtube-nocookie.com/embed/'
                f'{m.group(1)}" title="Vidéo" loading="lazy" allowfullscreen '
                'style="width:100%;aspect-ratio:16/9;border:0"></iframe></div>')
    if re.match(r'^https?://', lien.strip()):
        return (f'<p><a class="btn" href="{html.escape(lien.strip(), quote=True)}" '
                'target="_blank" rel="noopener">Voir la vidéo</a></p>')
    return ''


def date_fr(d):
    y, m, j = d.split('-')
    return f'{int(j)} {MOIS[int(m) - 1]} {y}'


def generer_page(art):
    tete = lire_gabarit('tete.html').replace('__TITRE__', html.escape(art['title'], quote=True))
    resume = texte_brut(corps_en_html(art['corps']), 150)
    tete = tete.replace('__DESCRIPTION__', html.escape(resume, quote=True))
    image = ''
    if art.get('image'):
        adresse = urllib.parse.quote(art["image"], safe="/")
        image = (f'<figure><img src="{html.escape(adresse, quote=True)}" '
                 f'alt="{html.escape(art["title"], quote=True)}" style="width:100%;height:auto"></figure>')
    section = (
        '<section class="sec"><div class="wrap narrow prose">'
        f'<small>{date_fr(art["date"])}</small>'
        f'<h2>{html.escape(art["title"])}</h2>'
        f'{image}{corps_en_html(art["corps"])}{bloc_video(art.get("video", ""))}'
        '</div></section>'
    )
    return tete + section + lire_gabarit('queue.html'), resume


def mettre_a_jour_liste(entrees):
    """Remplace la liste JavaScript const A=[...] de docs/actualites.html."""
    with open(PAGE_LISTE, encoding='utf-8') as f:
        page = f.read()
    m = re.search(r'const A=(\[.*?\])\n', page, flags=re.S)
    if not m:
        raise RuntimeError('liste const A=[...] introuvable dans docs/actualites.html')
    existantes = json.loads(m.group(1))
    # on garde les anciens articles et ceux qui ne sont pas générés ici
    gardees = [e for e in existantes if not MOTIF_DATE_FICHIER.match(os.path.basename(e[3]))]
    toutes = gardees + entrees
    toutes.sort(key=lambda e: e[1], reverse=True)
    donnees = json.dumps(toutes, ensure_ascii=False).replace('</', '<\\/')
    nouvelle = page[:m.start(1)] + donnees + page[m.end(1):]
    with open(PAGE_LISTE, 'w', encoding='utf-8') as f:
        f.write(nouvelle)


def main():
    os.makedirs(DOSSIER_ACTU, exist_ok=True)
    fichiers = sorted(glob.glob(os.path.join(DOSSIER_ARTICLES, '*.md')))
    articles = [lire_article(f) for f in fichiers]
    publies = [a for a in articles if a['publie']]

    generes = set()
    entrees = []
    for art in publies:
        nom_page = f"{art['nom']}.html"
        if not MOTIF_DATE_FICHIER.match(nom_page):
            raise ValueError(f"{art['nom']} : le fichier doit commencer par AAAA-MM-JJ-")
        page, resume = generer_page(art)
        with open(os.path.join(DOSSIER_ACTU, nom_page), 'w', encoding='utf-8') as f:
            f.write(page)
        generes.add(nom_page)
        entrees.append([art['title'], art['date'], resume, f'actualites/{nom_page}'])

    # supprimer les pages d'articles retirées du dossier contenu/
    for ancienne in glob.glob(os.path.join(DOSSIER_ACTU, '*.html')):
        nom = os.path.basename(ancienne)
        if MOTIF_DATE_FICHIER.match(nom) and nom not in generes:
            os.remove(ancienne)
            print(f'supprimé : docs/actualites/{nom}')

    mettre_a_jour_liste(entrees)
    print(f'{len(publies)} article(s) publié(s) sur {len(articles)} fichier(s).')
    return 0


if __name__ == '__main__':
    sys.exit(main())
