# Plan : espace d'administration du site VCA (dossier de reprise)

Écrit pour la prochaine session de travail. À lire avant d'agir.

## 1. Situation actuelle
- Client : **Valor Consultancy Africa (VCA)**, cabinet de conseil. Site : `https://www.valorconsultancyafrica.com`.
- Ancien site : WordPress (thème Consultio, Elementor), devenu inutilisable (compromission, hébergement suspendu). Les données ont été sauvegardées hors de ce dépôt.
- Nouveau site : **site statique** généré par script et publié sur **GitHub Pages** (dépôt `doneltchuisseu/Valor-consultancy`, branche `main`, dossier `docs/`, fichier `docs/CNAME`). Le DNS passe par Cloudflare (compte gratuit de l'utilisateur).
- Génération : `outils/construire_site.py` lit `outils/contenu_wordpress.json` (articles, pages, services, formations de l'ancien site) et `outils/structure_pages.json` (structure Elementor), ajoute les images reçues, puis écrit le site dans `dist2/` (à copier dans `docs/` en gardant `CNAME`). Les chemins du script pointent vers l'environnement d'origine (variables `U08`, `REPO`, `U`).
- Images : dans `docs/wp-content/uploads/pool/`, retrouvées par nom de fichier (avec correspondance des tailles WordPress). Environ 280 images d'anciens articles manquent encore ; les articles sans texte ni image sont masqués en attendant.
- La feuille de style est appelée avec `?v=<horodatage>` pour contourner le cache.

## 2. Besoin
Le client veut **publier presque chaque jour** (articles de veille, événements, photos, vidéos) et n'a plus d'espace d'administration. Un premier compte doit être créé pour une personne de l'équipe (l'adresse est transmise séparément, ne pas la publier ici). L'utilisateur n'est pas développeur et souhaite des réponses courtes, en français.

## 3. Solution recommandée (sans serveur)
1. **Contenu modifiable dans le dépôt** : les nouveaux articles sont des fichiers texte (titre, date, photos, texte, lien YouTube optionnel) dans `contenu/articles/`, les photos dans un dossier d'images du dépôt. Les anciens articles (JSON) restent affichés.
2. **Publication automatique** : une action GitHub (`.github/workflows/`) relance `construire_site.py` à chaque modification du contenu et met à jour `docs/`. Si le jeton de la session refuse de créer ce fichier, l'utilisateur l'ajoute depuis l'interface web de GitHub.
3. **Interface de publication** pour non-techniciens : **Pages CMS** (app.pagescms.org, connexion avec GitHub, gratuit) configuré par un fichier `.pages.yml`. Alternative : Decap CMS dans `/admin` avec un relais d'authentification GitHub sur Cloudflare Workers.
4. **Comptes** : chaque personne crée un compte GitHub gratuit ; le propriétaire du dépôt l'invite comme collaborateur (Settings, Collaborators). Aucun mot de passe n'est partagé.
5. **Vidéos** : hébergées sur YouTube et intégrées par lien. Photos : compression automatique recommandée.

## 4. Tâches pour la prochaine session
1. Rendre `construire_site.py` autonome : lire les images depuis le dépôt et non depuis des zips locaux ; chemins relatifs.
2. Définir le format d'un article et fusionner anciens et nouveaux articles (accueil, Actualités, recherche, pages d'article).
3. Ajouter l'action GitHub de publication automatique, sans supprimer `docs/CNAME`.
4. Configurer Pages CMS (`.pages.yml`) : collection « Articles » (titre, date, texte, image, vidéo) et « Photos de l'agenda ».
5. Inviter le premier compte et tester une publication de bout en bout avec le client.
6. Écrire un mode d'emploi très court pour le client.

## 5. Règles
- **Ne jamais publier** dans ce dépôt (public) : fichiers `.sql`, adresses e-mail privées, mots de passe, identifiants.
- Réponses sobres : l'utilisateur veut peu de texte et des étapes précises.
