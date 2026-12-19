# FullConvert

Site de conversion de fichiers. **Les conversions se font dans le navigateur** : les fichiers ne sont jamais envoyés au serveur.
Django ne sert qu'aux pages, aux comptes et au quota (combien de conversions, quelle taille, quelles options selon la formule).

## Ce qui est pris en charge

| Type | Entrée | Sortie |
|---|---|---|
| Images | JPG, PNG, WEBP, HEIC/HEIF, GIF, BMP, SVG, AVIF | JPG, PNG, WEBP, PDF (un par image ou un seul PDF) |
| PDF | PDF | PNG/JPG par page, texte, découpage par page, fusion |
| Word | DOCX | PDF, HTML, texte |
| Tableurs | XLSX, XLS, ODS, CSV, TSV | XLSX, ODS, CSV, JSON, HTML, PDF |
| Texte | TXT, MD, HTML | PDF, HTML / texte |
| Vidéo | MP4, MOV, WEBM, MKV, AVI… | MP4, WEBM, GIF (10 s), MP3, WAV |
| Audio | MP3, WAV, OGG, M4A, FLAC, AAC… | MP3, WAV, OGG, M4A, FLAC |

Non pris en charge pour l'instant : PowerPoint (PPT/PPTX) et l'ancien Word (.doc).
Limite connue : Word → PDF reproduit le contenu (titres, texte, tableaux, images) mais pas la mise en page exacte.

## Formules (modifiables dans `config/settings.py` → `PLAN_LIMITS`)

| Formule | Conversions / 24 h | Taille max | Plusieurs fichiers | Audio / vidéo |
|---|---|---|---|---|
| Visiteur | 3 | 25 Mo | non | non |
| Gratuit (compte) | 10 | 100 Mo | non | oui |
| Pro | illimité | 2 Go | oui | oui |

## Paiement Pro en USDT

1. Le client connecté va sur **Tarifs → Payer en USDT** (`/compte/payer/`). Il choisit le réseau (TRC20, BEP20 ou ERC20,
   seuls ceux qui ont une adresse sont proposés), voit l'adresse, le montant et un QR code, envoie les USDT depuis son portefeuille, puis colle le hash de la transaction.
2. Vous recevez un e-mail à `CONTACT_EMAIL` (si l'envoi SMTP est configuré) avec le lien vers l'explorateur.
3. Dans `/admin/` → **Paiements USDT**, ouvrez le lien « Voir sur l'explorateur » et vérifiez : bonne adresse
   de destination, bon montant, transaction confirmée. Puis action **« Valider et activer Pro »** (ou « Refuser »).
   Valider prolonge Pro de `PRO_DURATION_DAYS` jours à partir de la fin de l'abonnement en cours.

Vous pouvez toujours passer un utilisateur en Pro à la main : `/admin/` → Profiles → formule « Pro » et date de fin.

## Lancer en local (Windows)

```powershell
cd D:\Oks\Convertisseur
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
$env:DJANGO_DEBUG = "1"          # obligatoire en local : le mode debug est désactivé par défaut
python manage.py migrate          # crée aussi la table du cache (django_cache)
python manage.py createsuperuser
python manage.py runserver
```
Puis ouvrir http://127.0.0.1:8000

Tests : `python manage.py test`

## Déployer sur Render

1. Pousser ce dossier dans un nouveau dépôt GitHub.
2. Sur Render : **New → Blueprint**, choisir le dépôt : `render.yaml` crée le site et la base PostgreSQL.
3. Adapter `DJANGO_ALLOWED_HOSTS` et `DJANGO_CSRF_TRUSTED_ORIGINS` si vous ajoutez un nom de domaine.
4. Créer l'administrateur depuis le Shell Render : `python manage.py createsuperuser`.
5. Renseigner les variables demandées par le Blueprint : `CONTACT_EMAIL`, et pour les e-mails
   (mot de passe oublié) `EMAIL_HOST`, `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD`, `DEFAULT_FROM_EMAIL`.
   Sans `EMAIL_HOST`, les e-mails sont seulement écrits dans les journaux.
6. Planifier chaque jour `python manage.py purge_conversions` (Cron Job Render) : efface les traces
   de conversion, dont les IP, au-delà de `CONVERSION_RETENTION_DAYS` jours (90 par défaut).

### Variables d'environnement

| Variable | Rôle |
|---|---|
| `DJANGO_SECRET_KEY` | Obligatoire hors debug ; le site refuse de démarrer sans elle |
| `DJANGO_DEBUG` | `1` en local uniquement |
| `CLIENT_IP_HEADER` | En-tête contenant l'IP réelle, posé par le proxy (`HTTP_TRUE_CLIENT_IP` sur Render). `X-Forwarded-For` n'est jamais lu car falsifiable |
| `CONTACT_EMAIL` | Adresse affichée sur les pages Contact, CGU et Confidentialité |
| `EMAIL_HOST`, `EMAIL_PORT`, `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD`, `EMAIL_USE_TLS`, `DEFAULT_FROM_EMAIL` | Envoi d'e-mails SMTP |
| `CONVERSION_RETENTION_DAYS` | Durée de conservation des traces de conversion |
| `USDT_TRC20_ADDRESS` | Adresse USDT de réception sur TRON (TRC20). Vide = réseau non proposé |
| `USDT_BEP20_ADDRESS` | Adresse USDT de réception sur BNB Smart Chain (BEP20). Vide = réseau non proposé |
| `USDT_ERC20_ADDRESS` | Adresse USDT de réception sur Ethereum (ERC20). Vide = réseau non proposé. Frais élevés pour le client |
| `USDT_WALLET_ADDRESS`, `USDT_NETWORK` | Ancienne configuration à une seule adresse, encore acceptée |
| `PRO_PRICE_USDT` | Prix de Pro en USDT pour 30 jours (défaut `10`) |
| `PRO_DURATION_DAYS` | Durée de Pro achetée (défaut `30` jours) |

## Structure

- `accounts/` : inscription, connexion, profil (formule Gratuit/Pro)
- `converter/` : pages, API de quota (`/api/quota/`, `/api/autoriser/`), historique des conversions (sans contenu)
- `static/js/app.js` : toutes les conversions
- `static/vendor/` : bibliothèques auto-hébergées (versions et licences dans `VERSIONS.txt`)

## Pages et sécurité

- Mot de passe oublié : `/mot-de-passe/oublie/`
- Pages légales : `/mentions-legales/`, `/cgu/`, `/confidentialite/`, `/contact/` (les passages entre crochets sont à compléter)
- `robots.txt` et `sitemap.xml`
- Limitation des tentatives par IP (connexion, inscription, mot de passe oublié, API) : `RATE_LIMITS` dans `config/settings.py`

## À faire ensuite

- Vérification automatique des paiements USDT (API TronGrid) et/ou paiement par carte ou Mobile Money
- Mettre à jour `static/vendor/xlsx.full.min.js` (0.18.5, vulnérable : CVE-2023-30533 et CVE-2024-22363)
  vers la version 0.20.3 publiée sur https://cdn.sheetjs.com
- Compléter les mentions légales et les CGU
- Le quota est contrôlé côté serveur, mais comme la conversion est locale, un développeur déterminé
  pourrait l'appeler sans passer par l'interface : c'est le compromis du traitement dans le navigateur.
