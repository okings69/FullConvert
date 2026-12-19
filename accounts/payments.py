"""Réseaux USDT acceptés pour payer la formule Pro."""
from django.conf import settings

NETWORKS = {
    "TRC20": {
        "label": "TRON (TRC20)",
        "short": "TRC20",
        "others": "Ethereum (ERC20), BNB Smart Chain (BEP20) ou tout autre réseau",
        "fees": "frais faibles, environ 1 USDT",
    },
    "BEP20": {
        "label": "BNB Smart Chain (BEP20)",
        "short": "BEP20",
        "others": "TRON (TRC20), Ethereum (ERC20) ou tout autre réseau",
        "fees": "frais très faibles, payés en BNB",
    },
    "ERC20": {
        "label": "Ethereum (ERC20)",
        "short": "ERC20",
        "others": "TRON (TRC20), BNB Smart Chain (BEP20) ou tout autre réseau",
        "fees": "frais élevés, payés en ETH, qui peuvent dépasser plusieurs USDT : préférez TRC20 si vous le pouvez",
    },
}


def available_wallets():
    """Réseaux proposés, dans l'ordre d'affichage : {réseau: adresse}."""
    wallets = {}
    configured = getattr(settings, "USDT_WALLETS", {}) or {}
    legacy_address = getattr(settings, "USDT_WALLET_ADDRESS", "")
    legacy_network = getattr(settings, "USDT_NETWORK", "TRC20")
    for network in NETWORKS:
        address = configured.get(network) or (legacy_address if legacy_network == network else "")
        if address:
            wallets[network] = address
    return wallets
