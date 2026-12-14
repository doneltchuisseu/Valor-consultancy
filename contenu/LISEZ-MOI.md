# Publier sur le site VCA

## Publier un article (sans savoir coder)
1. Ouvrir **https://app.pagescms.org**, se connecter avec son compte GitHub.
2. Choisir le dépôt `Valor-consultancy`, puis **Articles** → **Nouvel article**.
3. Remplir le titre, la date, la photo (facultatif), le lien YouTube (facultatif) et le texte.
4. Cliquer sur **Enregistrer**. L'article apparaît sur le site en 1 à 3 minutes.

Pour retirer un article sans le supprimer, décocher **Publié sur le site**.

## Calendrier de contenu
Dans **Pages CMS** → **Calendrier de contenu** : toutes les publications et modifications, classées par date.
- Les articles et pages modifiés y apparaissent **automatiquement**.
- Pour planifier un contenu à venir : **Nouvelle entrée**, statut **Prévu**, puis le passer à **Publié** une fois en ligne.
- Ce calendrier n'apparaît **pas** sur le site public.

## Dossiers
- `contenu/calendrier/` : une entrée par date et par contenu (géré par Pages CMS et automatiquement).
- `contenu/articles/` : un fichier par article (géré par Pages CMS, ne pas modifier à la main).
- `docs/contenu/images/` : photos envoyées depuis Pages CMS.
- `outils/publier_articles.py` : génère les pages (lancé automatiquement).
