import os
import json
import re
from libzim.reader import Archive
from libzim.search import Query, Searcher
from bs4 import BeautifulSoup

# --- CONFIGURATION ---
# 1. Zdrojový soubor (ZIM může být klidně na SSD, čtení disku nevadí a je rychlejší)
ZIM_FILE = "ws.zim" 

# 2. Nastavení cílového adresáře (Zde nastav cestu k externímu disku)
# Příklad Windows: "D:\\Wiki_Export" nebo "E:/"
# Příklad Linux/Mac: "/mnt/external_drive/wiki"
TARGET_DIR = "/Volumes/USB/WIKISKRIPTA" 
OUTPUT_FILENAME = "dataset_wikiskripta.jsonl"

LIMIT = None       # Nastav None pro export všeho
MIN_LENGTH = 200  # Ignorovat krátké texty

# --- VALIDATION & SETUP ---
# Spojíme cestu k adresáři a název souboru
OUTPUT_FILE = os.path.join(TARGET_DIR, OUTPUT_FILENAME)

# Kontrola, zda cílový adresář existuje. Pokud ne, skript by spadl nebo neuložil nic.
if not os.path.exists(TARGET_DIR):
    print(f"❌ CHYBA: Cílový adresář '{TARGET_DIR}' neexistuje!")
    print("   -> Připoj externí disk nebo vytvoř složku a zkus to znovu.")
    exit(1)

print(f"📂 Výstup bude uložen do: {OUTPUT_FILE}")

# --- KONFIGURACE ČIŠTĚNÍ ---
BAD_SELECTORS = [
    "script", "style", "noscript",
    ".mw-footer", "#footer",
    "#mw-navigation", ".mw-jump-link",
    "#catlinks", ".printfooter",
    ".noprint", ".ambox", ".mw-editsection",
    "table", ".thumb", ".infobox"
]

STOP_HEADERS = [
    "odkazy", "externí odkazy", "související články",
    "použitá literatura", "literatura", "reference", "poznámky"
]

# --- START PROCESSING ---
print(f"Loading {ZIM_FILE}...")
zim = Archive(ZIM_FILE)

print("Indexing articles (searching for 'a')...")
query = Query().set_query("a")
searcher = Searcher(zim)
search = searcher.search(query)
total_matches = search.getEstimatedMatches()
print(f"Found approximately {total_matches} entries.")

# --- HELPER FUNCTION ---
def clean_whitespace(text):
    text = re.sub(r'\n\s*\n', '\n\n', text) 
    lines = [line.strip() for line in text.split('\n')]
    return "\n".join(filter(None, lines))

# --- ITERATE AND EXTRACT ---
count = 0
BATCH_SIZE = 100
current_idx = 0

# Používáme buffering=10MB (zápis na disk proběhne až po naplnění bufferu)
# To je šetrnější k externímu disku (méně operací zápisu, větší bloky dat)
with open(OUTPUT_FILE, "w", encoding="utf-8", buffering=10*1024*1024) as f_out:
    
    while current_idx < total_matches:
        if LIMIT and count >= LIMIT:
            break

        results = search.getResults(current_idx, BATCH_SIZE)
        if not results:
            break

        for res_path in results:
            if LIMIT and count >= LIMIT:
                break

            try:
                entry = zim.get_entry_by_path(res_path)
                item = entry.get_item()

                if item.mimetype != "text/html":
                    continue

                content_bytes = bytes(item.content)
                soup = BeautifulSoup(content_bytes, "html.parser")

                title = soup.title.string if soup.title else "Unknown"
                if " - Wikipedia" in title:
                    title = title.replace(" - Wikipedia", "")

                for selector in BAD_SELECTORS:
                    for tag in soup.select(selector):
                        tag.decompose()

                content_root = soup.find(id="content") or soup.find("body") or soup
                if not content_root:
                    continue

                full_raw_text = content_root.get_text(separator="\n", strip=True)
                
                processed_lines = []
                for line in full_raw_text.split('\n'):
                    line_clean = line.strip()
                    if not line_clean:
                        continue
                    
                    if len(line_clean) < 50 and line_clean.lower() in STOP_HEADERS:
                        break 
                    
                    processed_lines.append(line_clean)

                final_body = "\n".join(processed_lines)

                if len(final_body) < MIN_LENGTH:
                    continue

                json_record = {
                    "title": title,
                    "text": f"{title}\n\n{final_body}"
                }

                f_out.write(json.dumps(json_record, ensure_ascii=False) + "\n")

                count += 1
                if count % 100 == 0:
                    print(f"Extracted {count} articles...")

            except Exception as e:
                continue

        current_idx += BATCH_SIZE

print(f"✅ Hotovo! Uloženo {count} článků na externí disk: '{OUTPUT_FILE}'.")