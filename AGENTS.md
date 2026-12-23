# FullConvert : consignes pour les agents de code

Site Django de conversion de fichiers, en français. **Les conversions se font dans le navigateur** : aucun fichier
n'est envoyé au serveur, qui ne gère que les pages, les comptes, le quota et le paiement.

À lire aussi : `README.md` (fonctionnalités, variables d'environnement, déploiement) et `docs/REPRISE.md`
(décisions prises, état actuel, points ouverts). S'il existe, `docs/prive/BACKLOG.md` contient le backlog ; ce dossier
n'est pas versionné, car le dépôt est public.

## Commandes

Python 3.12, comme en CI et sur Render. PowerShell (poste du propriétaire, `D:\Oks\Convertisseur`) :

```powershell
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
$env:DJANGO_DEBUG = "1"
python manage.py migrate
python manage.py runserver
```

Linux / macOS : `source .venv/bin/activate` et `export DJANGO_DEBUG=1`.

Avant de livrer :

```
python manage.py test
python manage.py makemigrations --check --dry-run
```

`makemigrations` a besoin de `DJANGO_DEBUG=1`, les tests non. La CI (`.github/workflows/tests.yml`) lance les tests
puis `pip-audit -r requirements.txt`. Il n'y a ni étape de build JavaScript, ni npm, ni tests automatiques du JavaScript :
vérifier à la main dans un navigateur toute modification de `static/js/app.js`.

## Où se trouve quoi

| Besoin | Fichier |
|---|---|
| Limites des formules, prix, réseaux USDT, limites de tentatives | `config/settings.py` |
| Catalogue d'outils de l'accueil | `converter/tools.py` |
| Toute la logique de conversion | `static/js/app.js` |
| Quota et IP du visiteur | `converter/quota.py` |
| Limitation des tentatives | `converter/ratelimit.py` |
| Comptes, formule Pro, paiements | `accounts/models.py`, `views.py`, `payments.py`, `admin.py` |
| Bibliothèques JavaScript et leurs versions | `static/vendor/`, `VERSIONS.txt` |

Un outil de `converter/tools.py` ne fait que prérégler le convertisseur : son `target` doit correspondre à une sortie
que `targetsFor()` propose dans `static/js/app.js`.

## Règles à respecter

- Ne jamais envoyer le contenu d'un fichier au serveur. C'est la promesse du site ; la changer est une décision du propriétaire.
- Toute conversion passe d'abord par `/api/autoriser/`, qui vérifie le quota et l'enregistre.
- Ne pas lire `X-Forwarded-For` : le client peut le falsifier. Utiliser `client_ip()`.
- Garder `DJANGO_DEBUG` à `0` par défaut et le refus de démarrer sans `DJANGO_SECRET_KEY`.
- Pro ne s'active qu'après vérification du paiement, par `UsdtPayment.approve()`. Jamais sur la simple déclaration du client.
- Ne modifier une adresse USDT que sur demande explicite du propriétaire, et la recopier caractère par caractère.
- Garder les bibliothèques JavaScript hébergées dans `static/vendor/`, sans CDN, et mettre à jour `VERSIONS.txt`.
- Ne pas renommer `converti-tout` et `converti-tout-db` dans `render.yaml` : Render créerait un nouveau service et une nouvelle base.
- Aucun secret ni document privé dans Git : le dépôt est public.
- Interface, commentaires et messages de commit en français. Nom affiché : `SITE_NAME`, jamais écrit en dur.
- Ajouter un test pour toute règle de quota, de sécurité ou de paiement modifiée.

Répondre au propriétaire en français, avec des commandes PowerShell.
