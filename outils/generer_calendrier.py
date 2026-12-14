#!/usr/bin/env python3
"""Remplit le Calendrier de contenu (contenu/calendrier/) à partir de l'historique Git.

Chaque modification faite depuis Pages CMS (commits « ... (via Pages CMS) »)
devient une entrée du calendrier : article créé / modifié / retiré, page modifiée.

- Le script peut être relancé sans risque : une entrée déjà présente n'est jamais
  réécrite (les notes ajoutées à la main sont donc conservées).
- Les entrées saisies à la main dans Pages CMS (ex. contenu « Prévu ») ne sont pas touchées.
"""
import glob
import json
import os
import re
import subprocess
import unicodedata

import yaml

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOSSIER = os.path.join(RACINE, 'contenu', 'calendrier')
# Page calendrier (grille) : adresse non référencée, non liée depuis le site
PAGE = os.path.join(RACINE, 'docs', 'calendrier-vca-k7x2q9m4', 'index.html')
GABARIT = os.path.join(RACINE, 'outils', 'gabarit', 'calendrier.html')
# Galerie de photos (même principe : adresse non référencée)
IMAGES = os.path.join(RACINE, 'docs', 'contenu', 'images')
PAGE_PHOTOS = os.path.join(RACINE, 'docs', 'photos-vca-m3q8z5', 'index.html')
GABARIT_PHOTOS = os.path.join(RACINE, 'outils', 'gabarit', 'photos.html')
EXTENSIONS = ('.jpg', '.jpeg', '.png', '.webp', '.gif')
ARCHIVES = os.path.join(RACINE, 'docs', 'wp-content', 'uploads', 'pool')
# Archives : on écarte logos, icônes, captures d'écran et fichiers trop petits
EXCLUS = ('logo', 'icon', 'favicon', 'capture', 'cropped', 'diagramme', 'carte-drapeau', 'sdg',
          'pdf', 'feedback', 'screenshot', 'bon-', 'banner', 'bandeau', 'flag', 'ishikawa', 'vector')
TAILLE_MIN = 30000  # octets

SUJET = re.compile(r'^(Create|Update|Delete) (contenu/(?:articles|pages)/\S+\.(?:md|yml)) \(via Pages CMS\)$')
ACTIONS = {
    'Create': ('Publié', 'publie'),
    'Update': ('Modifié', 'modifie'),
    'Delete': ('Retiré', 'retire'),
}
NOMS_PAGES = {
    'index': "Page Accueil", 'a-propos': "Page À propos", 'formations': "Page Formations",
    'services': "Page Services", 'nous-rejoindre': "Page Nous rejoindre", 'contact': "Page Contact",
}


def git(*args):
    r = subprocess.run(['git', '-c', 'core.quotepath=false', *args], cwd=RACINE,
                       capture_output=True, text=True, encoding='utf-8')
    return r.stdout if r.returncode == 0 else ''


def slug(texte, longueur=45):
    texte = unicodedata.normalize('NFKD', texte).encode('ascii', 'ignore').decode()
    texte = re.sub(r'[^a-z0-9]+', '-', texte.lower()).strip('-')
    return texte[:longueur].strip('-') or 'sans-titre'


def titre_article(commit, chemin, action):
    """Titre lu dans l'en-tête de l'article (avant suppression si l'article est retiré)."""
    ref = f'{commit}^:{chemin}' if action == 'Delete' else f'{commit}:{chemin}'
    m = re.match(r'---\n(.*?)\n---', git('show', ref), re.S)
    if m:
        try:
            titre = (yaml.safe_load(m.group(1)) or {}).get('title')
            if titre:
                return ' '.join(str(titre).split())
        except yaml.YAMLError:
            pass
    nom = os.path.basename(chemin)[:-3]
    return re.sub(r'^\d{4}-\d{2}-\d{2}-', '', nom).replace('-', ' ').capitalize()


def evenements():
    sortie = git('log', '--reverse', '--date=short', '--format=%H%x1f%ad%x1f%s')
    vus = set()
    for ligne in sortie.splitlines():
        try:
            commit, date, sujet = ligne.split('\x1f', 2)
        except ValueError:
            continue
        m = SUJET.match(sujet)
        if not m:
            continue
        action, chemin = m.groups()
        statut, code = ACTIONS[action]
        est_article = chemin.startswith('contenu/articles/')
        cle = (date, chemin, code)
        # plusieurs enregistrements le même jour = une seule ligne dans le calendrier
        if cle in vus or (action == 'Update' and (date, chemin, 'publie') in vus):
            continue
        vus.add(cle)
        if est_article:
            titre = titre_article(commit, chemin, action)
            type_, base = 'Article', os.path.basename(chemin)[:-3]
        else:
            base = os.path.basename(chemin).rsplit('.', 1)[0]
            titre = NOMS_PAGES.get(base, 'Page ' + base)
            type_ = 'Page'
        court = slug(re.sub(r'^\d{4}-\d{2}-\d{2}-', '', base))
        yield {'date': date, 'titre': titre, 'type': type_, 'statut': statut,
               'fichier': f'{date}-{code}-{court}.md'}


def ecrire(ev):
    chemin = os.path.join(DOSSIER, ev['fichier'])
    if os.path.exists(chemin):
        return False
    titre = ev['titre'].replace('"', '\\"')
    with open(chemin, 'w', encoding='utf-8') as f:
        f.write(f'---\ntitle: "{titre}"\ndate: {ev["date"]}\ntype: {ev["type"]}\n'
                f'statut: {ev["statut"]}\n---\n')
    return True


def lire_entrees():
    entrees = []
    for chemin in sorted(glob.glob(os.path.join(DOSSIER, '*.md'))):
        brut = open(chemin, encoding='utf-8').read()
        m = re.match(r'---\n(.*?)\n---\n?(.*)', brut, re.S)
        if not m:
            continue
        try:
            meta = yaml.safe_load(m.group(1)) or {}
        except yaml.YAMLError:
            continue
        if not meta.get('date'):
            continue
        type_ = str(meta.get('type', 'Autre'))
        titre = str(meta.get('title', ''))
        page = str(meta.get('page') or '')
        if not page and type_ == 'Article':
            page = 'Actualités'
        elif not page and titre.startswith('Page '):
            page = titre[5:]
        entrees.append({'date': str(meta['date'])[:10], 'titre': titre, 'type': type_,
                        'statut': str(meta.get('statut', 'Publié')), 'page': page,
                        'notes': m.group(2).strip()})
    return entrees


def ecrire_page():
    """Génère la page calendrier en grille (une seule page HTML autonome)."""
    donnees = json.dumps(lire_entrees(), ensure_ascii=False).replace('</', '<\\/')
    html = open(GABARIT, encoding='utf-8').read().replace('/*DONNEES*/[]', donnees)
    os.makedirs(os.path.dirname(PAGE), exist_ok=True)
    ancien = open(PAGE, encoding='utf-8').read() if os.path.exists(PAGE) else ''
    if ancien != html:
        with open(PAGE, 'w', encoding='utf-8') as f:
            f.write(html)


def _racine_nom(nom):
    """Nom sans .webp, ni suffixe -scaled / -LARGEURxHAUTEUR (pour regrouper les tailles d'une même photo)."""
    base = re.sub(r'\.webp$', '', nom, flags=re.I)
    base, _ = os.path.splitext(base)
    return re.sub(r'-(scaled|\d+x\d+)$', '', base).lower()


def photos_archives():
    """Une seule entrée par photo : la plus grande pour l'affichage, une taille moyenne en miniature."""
    from urllib.parse import quote
    if not os.path.isdir(ARCHIVES):
        return []
    groupes = {}
    for nom in os.listdir(ARCHIVES):
        if not re.sub(r'\.webp$', '', nom, flags=re.I).lower().endswith(('.jpg', '.jpeg', '.png')):
            continue
        racine = _racine_nom(nom)
        taille = os.path.getsize(os.path.join(ARCHIVES, nom))
        if any(x in racine for x in EXCLUS) or taille < TAILLE_MIN:
            continue
        groupes.setdefault(racine, []).append((taille, nom))
    photos = []
    for racine in sorted(groupes):
        variantes = groupes[racine]
        grand = max(variantes)[1]
        # miniature : plus petite variante d'au moins 300 px de large, sinon la grande
        minis = []
        for _, nom in variantes:
            m = re.search(r'-(\d+)x\d+', nom)
            if m and int(m.group(1)) >= 300:
                minis.append((int(m.group(1)), nom))
        mini = min(minis)[1] if minis else grand
        base = '/wp-content/uploads/pool/'
        photos.append({'nom': grand, 'url': base + quote(grand), 'mini': base + quote(mini),
                       'album': 'Archives'})
    return photos


def ecrire_galerie():
    """Génère la page « Photos » : photos récentes (Pages CMS) puis archives de l'ancien site."""
    from urllib.parse import quote
    photos = []
    if os.path.isdir(IMAGES):
        for nom in sorted(os.listdir(IMAGES), key=str.lower):
            if nom.lower().endswith(EXTENSIONS):
                url = '/contenu/images/' + quote(nom)
                photos.append({'nom': nom, 'url': url, 'mini': url, 'album': 'Récentes'})
    photos += photos_archives()
    donnees = json.dumps(photos, ensure_ascii=False).replace('</', '<\\/')
    html = open(GABARIT_PHOTOS, encoding='utf-8').read().replace('/*DONNEES*/[]', donnees)
    os.makedirs(os.path.dirname(PAGE_PHOTOS), exist_ok=True)
    ancien = open(PAGE_PHOTOS, encoding='utf-8').read() if os.path.exists(PAGE_PHOTOS) else ''
    if ancien != html:
        with open(PAGE_PHOTOS, 'w', encoding='utf-8') as f:
            f.write(html)


def main():
    os.makedirs(DOSSIER, exist_ok=True)
    crees = sum(ecrire(ev) for ev in evenements())
    ecrire_page()
    ecrire_galerie()
    print(f'Calendrier : {crees} nouvelle(s) entrée(s).')


if __name__ == '__main__':
    main()
