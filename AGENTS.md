# Maintenir le portail du gymnase

Travaillez sur une branche du dépôt. Conservez les identifiants et adresses publiques des activités, y compris les anciens noms des pages de rubrique. Le registre se trouve dans `portail/catalogue/routes-v46.txt`.

Pour une nouvelle activité, placez un seul HTML autonome et sa fiche bilingue embarquée dans `activites/`, ou utilisez `portail.py ajouter` avec un HTML et une fiche JSON. Le README contient le format et un exemple. Pour une mise à jour, partez du HTML source de l’activité. Les fichiers de `dist/` sont générés.

Fondez la description, l’objectif observable et le critère de réussite sur les interactions présentes dans le fichier. Réutilisez les identifiants de `themes.json` et de `programme.json`. Les cours proposés sont modifiables dans ce dernier. Pour les styles communs, utilisez les variables de `portail/interface/charte.css` et préservez les couleurs qui représentent des données.

Avant de livrer, lancez `python3 portail.py verifier`, `python3 -m unittest discover -s portail/tests` et `python3 portail.py construire`. Ouvrez le catalogue filtré et exercez l’interaction principale d’une activité modifiée en français et en anglais. Une pull request déclenche également la vérification.
