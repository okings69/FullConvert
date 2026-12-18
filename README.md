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

Pour passer un utilisateur en Pro (en attendant le paiement) : `/admin/` → Profiles → formule « Pro » et date de fin.

## Lancer en local (Windows)

```powershell
cd D:\Oks\Convertisseur
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python manage.py migrate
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

## Structure

- `accounts/` : inscription, connexion, profil (formule Gratuit/Pro)
- `converter/` : pages, API de quota (`/api/quota/`, `/api/autoriser/`), historique des conversions (sans contenu)
- `static/js/app.js` : toutes les conversions
- `static/vendor/` : bibliothèques auto-hébergées (versions et licences dans `VERSIONS.txt`)

## À faire ensuite

- Paiement de la formule Pro (Stripe et/ou Mobile Money) → mettre `plan="pro"` et `pro_until`
- Réinitialisation du mot de passe par e-mail (configurer un serveur SMTP)
- Le quota est contrôlé côté serveur, mais comme la conversion est locale, un développeur déterminé
  pourrait l'appeler sans passer par l'interface : c'est le compromis du traitement dans le navigateur.
