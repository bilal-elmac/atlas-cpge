# atlas-cpge : les lecteurs d'ATLAS

Des sessions Claude Code (sur le web, avec ton abonnement) relisent les pages d'ATLAS : chaque page est lue sur son image par un sous-agent Opus, avec les formules en LaTeX, puis comparée de nouveau à son image par un second sous-agent Opus qui corrige ce qui diffère. Le serveur ATLAS contrôle chaque rendu ; un document n'entre dans la base que quand toutes ses pages sont vérifiées. Aucune clé d'API n'est utilisée : tout passe par les sous-agents des sessions.

## Une fois par compte, dans Claude Code sur le web

1. **Relier le dépôt** : crée un environnement avec ce dépôt (`atlas-cpge`).
2. **Autoriser le réseau** : dans les réglages de l'environnement, donne l'accès réseau complet (ou ajoute le nom de ton serveur ATLAS, sans `https://`, plus `pypi.org` et `files.pythonhosted.org` pour le secours des images).
3. **Rien d'autre à régler** : aucune clé, aucune variable, aucun secret dans l'environnement.

## Lancer une session

Dans ATLAS, page **Accès**, carte **Lecteurs** : un seul bouton **Copier**. Le message est le même pour toutes les sessions et tous les comptes : ouvre une session et colle-le. Il porte en tête l'adresse du guichet ; la session l'enregistre elle-même et ne la met jamais dans git. Si la session n'est pas ouverte sur ce dépôt, le message lui dit de le cloner.

Plusieurs sessions peuvent tourner en même temps, sur plusieurs comptes. L'avancement se suit dans ATLAS, page **Travaux** (où la file se met aussi en pause).
