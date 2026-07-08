import os
import csv
import io
import re
import urllib.request
import discord

# --- IMPOSTAZIONI (lette dalle variabili d'ambiente su Render) ---
TOKEN = os.environ["DISCORD_TOKEN"]
CHANNEL_ID = int(os.environ["CHANNEL_ID"])
SHEET_CSV_URL = os.environ["SHEET_CSV_URL"]

intents = discord.Intents.default()
intents.message_content = True
client = discord.Client(intents=intents)


def scarica_righe():
    """Scarica il foglio ogni volta (così è sempre aggiornato)."""
    with urllib.request.urlopen(SHEET_CSV_URL) as risposta:
        dati = risposta.read().decode("utf-8")
    return list(csv.DictReader(io.StringIO(dati)))


def analizza_messaggio(testo):
    """Divide il messaggio in prezzo (numero) e corso (il resto)."""
    testo = testo.strip()
    match = re.search(r"\d+(?:[.,]\d+)?", testo)
    if not match:
        return None, None
    prezzo = match.group().replace(",", ".")
    corso = (testo[:match.start()] + testo[match.end():]).strip().lower()
    return prezzo, corso


def stessi_numeri(a, b):
    """Confronta due prezzi ignorando differenze di formato (es. 50 = 50.0)."""
    try:
        return float(a) == float(b)
    except ValueError:
        return a.strip() == b.strip()


def cerca(prezzo, corso):
    """Trova tutte le righe che combaciano con prezzo e (opzionale) corso."""
    risultati = []
    for riga in scarica_righe():
        p = (riga.get("Prezzo") or "").strip()
        nome = (riga.get("Nome_Corso") or "").strip().lower()
        if not stessi_numeri(p, prezzo):
            continue
        if corso and corso not in nome:
            continue
        risultati.append(riga)
    return risultati


@client.event
async def on_ready():
    print(f"Bot online come {client.user}")


@client.event
async def on_message(message):
    if message.author == client.user:
        return
    if message.channel.id != CHANNEL_ID:
        return

    testo = message.content.strip()
    if not testo:
        return

    prezzo, corso = analizza_messaggio(testo)
    if prezzo is None:
        await message.channel.send(
            "❓ Scrivi la **cifra** e la **sigla del corso**.\n"
            "Esempio: `1500 SCP`"
        )
        return

    risultati = cerca(prezzo, corso)

    if len(risultati) == 0:
        await message.channel.send(
            f"❌ Nessun coupon trovato per **{testo}**. Controlla cifra e corso."
        )

    elif len(risultati) == 1:
        coupon = risultati[0].get("Coupon", "").strip()
        await message.channel.send(f"🎟️ Coupon: **{coupon}**")

    else:
        righe_testo = []
        for r in risultati:
            nome = r.get("Nome_Corso", "").strip()
            coupon = r.get("Coupon", "").strip()
            categoria = r.get("Categoria", "").strip()
            righe_testo.append(
                f"• **Corso:** {nome}\n"
                f"  **Coupon:** {coupon}\n"
                f"  **Categoria:** {categoria}"
            )
        elenco = "\n\n".join(righe_testo)
        await message.channel.send(
            f"⚠️ Ho trovato più coupon per la tua richiesta. "
            f"Scegli quello con la **categoria** giusta:\n\n{elenco}"
        )


client.run(TOKEN)
