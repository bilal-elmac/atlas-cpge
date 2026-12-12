# atlas-cpge : les lecteurs d'ATLAS

Des sessions Claude Code (sur le web, avec ton abonnement) relisent les pages d'ATLAS en une seule passe : chaque page est lue sur son image par un sous-agent Opus, avec les formules en LaTeX ; le même sous-agent la recompare ensuite à l'image, point par point, corrige, et remplit la fiche du document (matière, chapitres, genre, niveau, titre). Le serveur ATLAS contrôle chaque rendu ; un document entre dans la base quand toutes ses pages sont acceptées. Une page tirée au hasard est relue à part pour mesurer la fidélité. Aucune clé d'API n'est utilisée : tout passe par les sous-agents des sessions.

## Une fois par compte, dans Claude Code sur le web

1. **Relier le dépôt** : crée un environnement avec ce dépôt (`atlas-cpge`).
2. **Autoriser le réseau** : dans les réglages de l'environnement, donne l'accès réseau complet (ou ajoute le nom de ton serveur ATLAS, sans `https://`, plus `pypi.org` et `files.pythonhosted.org` pour le secours des images).
3. **Rien d'autre à régler** : aucune clé, aucune variable, aucun secret dans l'environnement.

## Lancer une session

Dans ATLAS, page **Accès**, carte **Lecteurs** : un seul bouton **Copier**. Le message est le même pour toutes les sessions et tous les comptes : ouvre une session et colle-le. Il porte en tête l'adresse du guichet ; la session l'enregistre elle-même et ne la met jamais dans git. Si la session n'est pas ouverte sur ce dépôt, le message lui dit de le cloner.

Plusieurs sessions peuvent tourner en même temps, sur plusieurs comptes. L'avancement se suit dans ATLAS, page **Travaux** (où la file se met aussi en pause).
