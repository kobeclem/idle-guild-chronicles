"""Annonce sur Discord la version rangée dans publication/, en anglais.

L'adresse du salon (webhook) vient du secret GitHub DISCORD_WEBHOOK_URL : elle ne doit jamais être écrite dans ce dépôt, qui est public.
Le message de chaque version est dans annonce.json ; s'il manque, les nouveautés en anglais du jeu le remplacent.
    python3 discord/annoncer.py           envoie l'annonce
    python3 discord/annoncer.py --essai   montre le message sans rien envoyer
"""
import json
import os
import re
import sys
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ICI = Path(__file__).resolve().parent
DEPOT = os.environ.get("GITHUB_REPOSITORY", "kobeclem/idle-guild-chronicles")
BRUT = f"https://raw.githubusercontent.com/{DEPOT}/main/discord"


def message():
    jeu = json.loads((ICI.parent / "publication" / "derniere.json").read_text(encoding="utf-8"))
    v = jeu["v"]
    if not re.fullmatch(r"\d+\.\d+\.\d+", v):
        raise SystemExit("::error::Numéro de version illisible.")
    a = json.loads((ICI / "annonce.json").read_text(encoding="utf-8"))
    if a.get("v") != v:
        n = jeu["notes"][0].get("en") or jeu["notes"][0]
        a = {"titre": n["titre"], "intro": "", "points": ["• " + p for p in n["points"]]}
    texte = "\n\n".join(x for x in [a.get("intro", ""), *a["points"]] if x)
    if len(texte) > 3900:
        texte = texte[:3900].rsplit("\n\n", 1)[0] + "\n\n…"
    lien = f"https://github.com/{DEPOT}/releases/latest"
    carte = {
        "author": {"name": f"Beaconwardens · Patch {v}", "icon_url": f"{BRUT}/icone.png"},
        "title": f"⚔️ {a['titre']}"[:250],
        "url": f"https://github.com/{DEPOT}/releases/tag/v{v}",
        "description": texte,
        "color": 0xFFB84A,
        "fields": [
            {"name": "🎮 Already playing?", "value": "Open the game: the update is waiting for you.", "inline": True},
            {"name": "✨ New here?", "value": f"[Download for Windows]({lien})\nFree, and no pay to win.", "inline": True},
        ],
        "footer": {"text": "Relight the beacons."},
        "timestamp": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    }
    if (ICI / f"{v}.jpg").exists():
        carte["image"] = {"url": f"{BRUT}/{v}.jpg"}
    return v, {
        "username": "Beaconwardens",
        "avatar_url": f"{BRUT}/icone.png",
        "content": f"🔥 **Beaconwardens {v} is live!**",
        "allowed_mentions": {"parse": []},
        "embeds": [carte],
    }


def main():
    v, m = message()
    if "--essai" in sys.argv:
        print(json.dumps(m, ensure_ascii=False, indent=2))
        return
    url = os.environ.get("DISCORD_WEBHOOK_URL", "").strip()
    if not url:
        print("::warning::Pas d'annonce Discord : ajoutez le secret DISCORD_WEBHOOK_URL dans Settings, Secrets and variables, Actions.")
        return
    if not re.match(r"https://(ptb\.|canary\.)?discord(app)?\.com/api/webhooks/\d+/", url):
        raise SystemExit("::error::Le secret DISCORD_WEBHOOK_URL n'est pas une adresse de webhook Discord.")
    r = urllib.request.Request(
        url,
        data=json.dumps(m).encode("utf-8"),
        headers={"Content-Type": "application/json", "User-Agent": "Beaconwardens (https://github.com/kobeclem, 1.0)"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(r, timeout=30) as q:
            print(f"::notice::Version {v} annoncée sur Discord ({q.status}).")
    except urllib.error.HTTPError as e:
        # l'adresse n'est jamais écrite dans le journal, qui est public
        raise SystemExit(f"::error::Discord a refusé l'annonce (code {e.code}). 401 ou 404 : le webhook n'existe plus, il faut en refaire un.") from None
    except urllib.error.URLError:
        raise SystemExit("::error::Discord n'a pas répondu. Relancez « Discord Release Announcement ».") from None


main()
