#!/usr/bin/env python3
"""Remplit le Calendrier de contenu (contenu/calendrier/) à partir de l'historique Git.

Chaque modification faite depuis Pages CMS (commits « ... (via Pages CMS) »)
devient une entrée du calendrier : article créé / modifié / retiré, page modifiée.

- Le script peut être relancé sans risque : une entrée déjà présente n'est jamais
  réécrite (les notes ajoutées à la main sont donc conservées).
- Les entrées saisies à la main dans Pages CMS (ex. contenu « Prévu ») ne sont pas touchées.
"""
import os
import re
import subprocess
import unicodedata

import yaml

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOSSIER = os.path.join(RACINE, 'contenu', 'calendrier')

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


def main():
    os.makedirs(DOSSIER, exist_ok=True)
    crees = sum(ecrire(ev) for ev in evenements())
    print(f'Calendrier : {crees} nouvelle(s) entrée(s).')


if __name__ == '__main__':
    main()
