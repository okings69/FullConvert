# Reprise du projet

État au 23 décembre 2026, code au commit `98dd34b`. Ce document rassemble ce que le code ne dit pas.

## Vérifié le 23 décembre 2026

- Installation depuis zéro, migrations sur une base vide et lancement local : OK. Les pages principales répondent.
- Les 35 tests passent.
- **La CI est rouge sur `main`** : l'étape `pip-audit` échoue, car Django 5.1.15 a des failles connues, corrigées
  seulement à partir de la série 5.2.
- Non vérifié : le site en ligne sur Render et les conversions dans un navigateur.

## Décisions du propriétaire

| Sujet | Décision |
|---|---|
| Nom | FullConvert (anciennement ConvertiTout) |
| Inspiration | iLovePDF pour le catalogue d'outils et le modèle gratuit / premium, sans copier la marque |
| Prix | Pro à 10 USDT pour 30 jours |
| Paiement | USDT envoyé directement sur le portefeuille du propriétaire, validation manuelle dans `/admin/` |
| Réseaux | TRC20 et ERC20 actifs. BEP20 accepté, mais masqué tant que `USDT_BEP20_ADDRESS` est vide |
| Tableau blanc Boardspace | Dans le backlog, après le lancement. Reste à choisir : le réécrire en Django ou relier l'application .NET existante |

L'hébergement est prévu sur Render, avec Cloudflare devant pour le domaine et le cache. Cloudflare seul a été
étudié : il faudrait réécrire toute la partie serveur.

## À faire en premier

1. **Passer à Django 5.2** : `Django>=5.2,<5.3` dans `requirements.txt`. Essai fait à part avec Django 5.2.20 :
   les 35 tests passent et `pip-audit` ne signale plus rien.
2. **Mettre à jour `static/vendor/xlsx.full.min.js`** (0.18.5, CVE-2023-30533 et CVE-2024-22363) vers 0.20.3 ou plus,
   depuis https://cdn.sheetjs.com. La version corrigée n'est pas sur npm. Tester ensuite XLSX, ODS et CSV dans le navigateur.
3. **Compléter les passages entre crochets** de `templates/legal/` : mentions légales, CGU, confidentialité.

## À faire par le propriétaire sur Render

- Vérifier que `DJANGO_ALLOWED_HOSTS` et `DJANGO_CSRF_TRUSTED_ORIGINS` correspondent à l'adresse réelle du site :
  `render.yaml` suppose `converti-tout.onrender.com`, alors que le service s'appellerait « FullConvert ».
- Renseigner `CONTACT_EMAIL` et les variables SMTP. Sans elles, ni e-mail de mot de passe oublié, ni alerte de paiement.
- Vérifier que `PRO_PRICE_USDT` vaut `10` et que les adresses USDT sont les bonnes.
- Planifier `python manage.py purge_conversions` chaque jour.

## Questions ouvertes

- Adresse BEP20 à fournir.
- Pays où l'entreprise sera déclarée : il détermine les paiements par carte ou Mobile Money possibles.
- Traitement côté serveur pour PDF vers Word et PowerPoint : il romprait la promesse de confidentialité.
- Publicité sur la formule gratuite.

## Maquettes

Captures du design actuel : [ordinateur](design/accueil-ordinateur.png), [mobile](design/accueil-mobile.png).
