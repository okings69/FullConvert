"""Catalogue des outils affichés sur l'accueil.

Chaque outil préconfigure le convertisseur : types de fichiers acceptés (`accept`)
et format de sortie présélectionné (`target`). Aucune logique de conversion ici :
tout se passe dans static/js/app.js.
"""

FAMILIES = [
    ("pdf", "PDF"),
    ("to-pdf", "Convertir en PDF"),
    ("image", "Images"),
    ("office", "Bureautique"),
    ("media", "Audio et vidéo"),
]

TOOLS = [
    # PDF
    {"family": "pdf", "title": "Fusionner des PDF", "desc": "Assemblez plusieurs PDF en un seul document, dans l'ordre choisi.", "accept": ".pdf", "target": "pdf-merge", "multiple": True, "badge": "PDF"},
    {"family": "pdf", "title": "Diviser un PDF", "desc": "Séparez chaque page dans son propre fichier PDF.", "accept": ".pdf", "target": "pdf-split", "badge": "PDF"},
    {"family": "pdf", "title": "PDF en JPG", "desc": "Transformez chaque page en image JPG.", "accept": ".pdf", "target": "jpg", "badge": "PDF"},
    {"family": "pdf", "title": "PDF en PNG", "desc": "Des images PNG nettes, une par page.", "accept": ".pdf", "target": "png", "badge": "PDF"},
    {"family": "pdf", "title": "PDF en texte", "desc": "Récupérez le texte d'un PDF dans un fichier .txt.", "accept": ".pdf", "target": "txt", "badge": "PDF"},
    # Vers PDF
    {"family": "to-pdf", "title": "JPG en PDF", "desc": "Photos et images réunies dans un PDF.", "accept": "image/*,.heic,.heif", "target": "pdf-merge pdf", "multiple": True, "badge": "IMG"},
    {"family": "to-pdf", "title": "Word en PDF", "desc": "Vos documents .docx en PDF, sans logiciel.", "accept": ".docx", "target": "pdf", "badge": "DOC"},
    {"family": "to-pdf", "title": "Excel en PDF", "desc": "Un tableur XLSX, ODS ou CSV prêt à imprimer.", "accept": ".xlsx,.xls,.ods,.csv,.tsv", "target": "pdf", "badge": "XLS"},
    {"family": "to-pdf", "title": "Texte en PDF", "desc": "TXT, Markdown ou HTML mis en page en PDF.", "accept": ".txt,.md,.html,.htm", "target": "pdf", "badge": "TXT"},
    # Images
    {"family": "image", "title": "HEIC en JPG", "desc": "Les photos d'iPhone lisibles partout.", "accept": ".heic,.heif", "target": "jpg", "badge": "HEIC"},
    {"family": "image", "title": "PNG en JPG", "desc": "Des images plus légères pour le web et l'e-mail.", "accept": ".png", "target": "jpg", "badge": "PNG"},
    {"family": "image", "title": "JPG en PNG", "desc": "Un format sans perte pour vos retouches.", "accept": ".jpg,.jpeg", "target": "png", "badge": "JPG"},
    {"family": "image", "title": "Image en WEBP", "desc": "Le format moderne, idéal pour accélérer un site.", "accept": "image/*", "target": "webp", "badge": "WEBP"},
    # Bureautique
    {"family": "office", "title": "Excel en CSV", "desc": "Exportez une feuille de calcul en CSV.", "accept": ".xlsx,.xls,.ods", "target": "csv", "badge": "XLS"},
    {"family": "office", "title": "CSV en Excel", "desc": "Ouvrez proprement un CSV dans Excel.", "accept": ".csv,.tsv", "target": "xlsx", "badge": "CSV"},
    {"family": "office", "title": "Tableur en JSON", "desc": "Des données prêtes pour vos applications.", "accept": ".xlsx,.xls,.ods,.csv,.tsv", "target": "json", "badge": "JSON"},
    {"family": "office", "title": "Word en HTML", "desc": "Publiez un document Word sur le web.", "accept": ".docx", "target": "html", "badge": "DOC"},
    # Audio / vidéo
    {"family": "media", "title": "Vidéo en MP3", "desc": "Gardez seulement le son d'une vidéo.", "accept": "video/*,.mkv,.avi", "target": "mp3", "badge": "MP3", "account": True},
    {"family": "media", "title": "Vidéo en GIF", "desc": "Un GIF animé à partir des 10 premières secondes.", "accept": "video/*,.mkv,.avi", "target": "gif", "badge": "GIF", "account": True},
    {"family": "media", "title": "MOV en MP4", "desc": "Les vidéos d'iPhone compatibles partout.", "accept": ".mov,video/*", "target": "mp4", "badge": "MP4", "account": True},
    {"family": "media", "title": "Convertir un audio", "desc": "MP3, WAV, OGG, M4A ou FLAC, dans tous les sens.", "accept": "audio/*,.amr,.opus", "target": "mp3", "badge": "AUDIO", "account": True},
]
