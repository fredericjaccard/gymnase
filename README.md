# Activités interactives du gymnase

Ce dépôt alimente **gymnase.fredericjaccard.com**. Chaque activité a une adresse publique stable, un HTML source et une fiche pédagogique. Le catalogue, les sept rubriques historiques et les activités prêtes à diffuser sont générés ensemble. Les URL imprimées dans les QR codes figurent dans `portail/catalogue/routes-v46.txt`.

## Ouvrir le site sur son ordinateur

**Pour utiliser les activités**, extrayez le ZIP avec **Extraire tout**. Dans le dossier extrait, ouvrez `site/index.html` dans votre navigateur. Le catalogue et les activités s’ouvrent directement, sans installation.

**Pour prévisualiser vos modifications**, utilisez Python 3.9 ou plus récent. Sous Windows, ouvrez le dossier qui contient `portail.py` (le dossier `projet` dans l’archive), faites un clic droit dans un espace vide et choisissez **Ouvrir dans le Terminal**. Lancez la commande suivante.

```powershell
py -3 portail.py apercu
```

Si votre installation de Python utilise la commande `python`, lancez `python portail.py apercu`. Sur macOS ou Linux, ouvrez le terminal dans le même dossier et lancez la commande suivante.

```sh
python3 portail.py apercu
```

Le navigateur ouvre le catalogue. Gardez le terminal ouvert pendant la visite et arrêtez-le avec Ctrl+C. Après une modification des sources, relancez la commande. Pour changer de port, ajoutez `--port 8100`. Sur Windows, l’équivalent de `python3` dans les exemples est `py -3`.

## Ajouter une activité

**Un seul fichier à déposer.** Demandez à votre agent local, à Kimi ou à ChatGPT un HTML complet avec sa fiche bilingue dans une balise `script` de type JSON (exemple ci-dessous). Placez le fichier dans **activites/**, avec le même nom que le champ `file`. Au prochain aperçu ou à la publication, il apparaît dans les recherches, ses cours et sa rubrique.

Consigne à réutiliser avec un agent qui dispose du dépôt :

> Intègre ce HTML au portail en suivant AGENTS.md. À partir des exercices réels, rédige en français et en anglais un objectif observable, un critère de réussite, une description et les mots-clés. Choisis le thème, le sous-thème et les objectifs parmi ceux du catalogue. Garde le nom public du HTML. Signale les choix pédagogiques à relire et vérifie la génération.

Ce bloc, inclus à l’intérieur du HTML, suffirait à référencer une nouvelle activité de conversion.

```html
<script type="application/json" id="fiche-portail">
{
  "id": "atelier_octet",
  "file": "atelier_octet.html",
  "theme": "representation_information",
  "emoji": "🔢",
  "sub": "bases",
  "objectives": ["rep-binaire"],
  "title": {"fr": "Atelier de l’octet", "en": "Byte workshop"},
  "description": {"fr": "Activez les bits d’un octet pour former le nombre demandé.", "en": "Switch bits on to represent the requested number."},
  "goal": {"fr": "Représenter un entier de 0 à 255 sur huit bits.", "en": "Represent an integer from 0 to 255 using eight bits."},
  "success": {"fr": "La somme des poids des bits activés donne l’entier demandé.", "en": "The weights of the active bits add up to the requested integer."},
  "keywords": {"fr": ["octet", "binaire", "bits"], "en": ["byte", "binary", "bits"]}
}
</script>
```

Si votre générateur renvoie un HTML et une fiche JSON séparés, cette commande classe les deux dans `activites/<id>/`.

```sh
python3 portail.py ajouter chemin/atelier_octet.html --fiche chemin/fiche.json
```

Pour **mettre à jour une activité existante**, modifiez son `activite.html` dans le projet, ou importez votre nouveau HTML sous son nom public, par exemple `python3 portail.py ajouter chemin/kruskal.html`. L’import reprend la fiche existante. Le champ `file` détermine l’adresse des QR codes. Pour une activité ajoutée sous forme de fichier unique, modifiez ce fichier sur place.

## Adapter les cours et la charte

| Modification souhaitée | Fichier à ouvrir |
| --- | --- |
| Objectif à annoncer à l’élève, critère de réussite, description, mots-clés | `activites/<id>/fiche.json` ou fiche embarquée dans le HTML |
| Noms des thèmes et sous-thèmes, traductions, émoji et palette par thème | `portail/catalogue/themes.json` |
| Années, objectifs de recherche, rattachements au programme et liens officiels | `portail/catalogue/programme.json` |
| Couleurs, police, arrondis et présentation du bloc Objectif | `portail/interface/charte.css` |
| Mise en page de l’accueil et des cartes | `portail/interface/catalogue.css` et `catalogue.html` |
| Ordre du tri facultatif « Sélection du catalogue », service d’avis | `portail/catalogue/site.json` |

Les cartes sont classées par titre de A à Z dans la langue affichée. Lorsqu’un thème possède un champ `overview`, le tri par défaut suit l’ordre pédagogique de son manifeste. Dans `themes.json`, `colors.background` règle le fond pastel, `colors.border` la bordure et `colors.text` le libellé du thème. Le champ facultatif `emoji` de chaque fiche personnalise sa carte. Si vous l’omettez pour une nouvelle activité, la carte reprend l’émoji de son thème.

Les regroupements **1M, 2M, 1C et 2C** constituent une progression pédagogique modifiable. « Mathématiques » rassemble les prolongements. Les liens EM et ECG renvoient aux plans vaudois indiqués dans `programme.json`. Les objectifs en tête des activités sont formulés pour les exercices. Pour déplacer toutes les activités liées à un objectif, éditez son champ `courses`. Pour affecter une activité à des cours précis, renseignez par exemple `"course_overrides": {"kruskal": ["1M", "2M"]}`. L’onglet **Objectifs** affiche le nombre d’activités associées à chaque objectif du catalogue.

Une nouvelle génération intègre les réglages graphiques aux HTML diffusés. Les graphiques, couleurs porteuses de sens (circuits, pixels, graphes) et mises en page propres aux simulateurs restent éditables dans leur source. Un HTML distribué séparément correspond à la version exportée ce jour-là.

### Parcours Intelligence artificielle

Les cartes bilingues de `portail/catalogue/ia.json` correspondent aux HTML autonomes de `public/ia/`. Leur ordre suit celui du sommaire. Le bouton de vue d’ensemble ouvre `/ia/` et l’ancienne adresse `parcours_ia.html` reste utilisable. Ces deux points d’entrée sont exclus des compteurs. Pour actualiser le parcours, copier ensemble les pages reconstruites et le manifeste généré avec les sources IA.

## Publier avec GitHub

1. Pour l’installation initiale, préparez une branche de la v2, ouvrez une pull request et vérifiez le résultat de l’action **Catalogue du gymnase**. Son artefact `portail-gymnase` permet d’examiner le site construit.
2. Au moment de basculer le site, choisissez **Settings → Pages → Build and deployment → Source → GitHub Actions** dans le dépôt. Conservez le domaine personnalisé **gymnase.fredericjaccard.com**.
3. Fusionnez la branche dans **main**. Le workflow vérifie les fiches et les routes, exécute les tests, construit `dist/` puis le publie sur GitHub Pages. Les mises à jour suivantes utilisent le même circuit. Un seul ajout dans `activites/` suffit pour une application avec une fiche embarquée.

Pour vérifier le dépôt à la main ou exporter un HTML indépendant :

```sh
python3 portail.py verifier
python3 -m unittest discover -s portail/tests
python3 portail.py construire
python3 portail.py exporter kruskal --sortie kruskal-pour-la-classe.html
```

Le site complet apparaît dans `dist/`. Les sources se modifient dans `activites/` et `portail/`. Pour des ressources supplémentaires utilisées à l’exécution, reproduisez leur chemin public sous `public/` et versionnez-les avec l’activité.

## Utilisations et étoiles

Un lancement correspond à la première interaction avec un contrôle de l’activité pour une session d’onglet. Le classement porte sur les 30 derniers jours. Les étoiles répondent à « Cette activité vous a-t-elle aidé à atteindre son objectif ? ». L’élève peut modifier sa note. Une note donnée sur un navigateur partagé appartient au navigateur. Ces indicateurs décrivent l’usage et l’avis déclarés.

- **Site statique seul.** Le tri précise « sur cet appareil ». Les données sont stockées dans le navigateur. Pour essayer ce mode avec toutes les pages sur une même origine, servez `dist/` avec `python3 -m http.server 8100 --directory dist`.
- **Aperçu local.** La commande `apercu` démarre aussi le service de statistiques sur l’ordinateur. La base de l’aperçu est `.local/usage.sqlite`.
- **Classement partagé en ligne.** Hébergez le service Python sur une machine avec stockage persistant, derrière un relais HTTPS. Il expose `GET /api/stats`, `POST /api/launch` et `POST /api/rate`. Recopiez l’URL complète du préfixe (par exemple `https://stats.exemple.ch/api`) dans `stats_url`, puis republiez le site. Redémarrez le service après l’ajout d’une activité pour actualiser les identifiants acceptés.

```sh
python3 portail.py statistiques --base /chemin/persistant/usage.sqlite --origine https://gymnase.fredericjaccard.com --port 8001
```

Le service enregistre un jeton aléatoire distinct par activité et par type d’action, sous forme d’empreinte. La base contient les jours des lancements et les notes. La moyenne publique apparaît à partir de cinq avis. Les noms et les réponses aux exercices ne font pas partie des données transmises. Un même élève peut utiliser plusieurs navigateurs.
