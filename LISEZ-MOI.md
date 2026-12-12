# atlas-cpge : les lecteurs d'ATLAS

Des sessions Claude Code (sur le web, avec ton abonnement) relisent les pages d'ATLAS : chaque page est lue sur son image par un sous-agent, avec les formules en LaTeX, puis rendue au serveur ATLAS qui la contrôle. Aucune clé d'API n'est utilisée : tout passe par les sous-agents des sessions.

## Une fois par compte, dans Claude Code sur le web

1. **Relier le dépôt** : crée un environnement avec ce dépôt (`atlas-cpge`).
2. **Autoriser le réseau** : dans les réglages de l'environnement, donne l'accès réseau complet (ou ajoute le nom de ton serveur ATLAS, sans `https://`, plus `pypi.org` et `files.pythonhosted.org` pour le secours des images).
3. **Rien d'autre à régler** : aucune clé, aucune variable, aucun secret dans l'environnement.

## Lancer une session

Dans ATLAS, page **Accès**, carte **Lecteurs** : un bouton **Copier** par abonnement (Ultra, Pro 1, Pro 2). Copie le message de ce compte, ouvre une session dans l'environnement et colle-le. Le message porte en tête l'adresse du guichet et le nom du lecteur ; la session l'enregistre elle-même et ne la met jamais dans git.

Plusieurs sessions peuvent tourner en même temps, sur plusieurs comptes.
