import os
from libzim.reader import Archive
from libzim.search import Query, Searcher
from bs4 import BeautifulSoup

# --- CONFIGURATION ---
ZIM_FILE = "ws.zim"
OUTPUT_DIR = "extracted_texts"
LIMIT = 50  # Nastav None pro export všeho

# 1. ČISTÍCÍ SELEKTORY (Co smazat rovnou z HTML)
BAD_SELECTORS = [
    "script", "style", "noscript",
    ".mw-footer", "#footer",
    "#mw-navigation", ".mw-jump-link",
    "#catlinks", ".printfooter",
    ".noprint", ".ambox", ".mw-editsection"
]

# 2. STOP NADPISY (Jakmile narazíme na nadpis s tímto textem, končíme čtení článku)
# Vše pod těmito nadpisy bude ignorováno.
STOP_HEADERS = [
    "odkazy",
    "externí odkazy",
    "související články",
    "použitá literatura",
    "literatura",
    "reference",
    "poznámky"
]

# --- SETUP ---
if not os.path.exists(OUTPUT_DIR):
    os.makedirs(OUTPUT_DIR)

print(f"Loading {ZIM_FILE}...")
zim = Archive(ZIM_FILE)

print("Indexing articles (searching for 'a')...")
query = Query().set_query("a")
searcher = Searcher(zim)
search = searcher.search(query)
total_matches = search.getEstimatedMatches()
print(f"Found approximately {total_matches} entries to process.")

# --- ITERATE AND EXTRACT ---
count = 0
BATCH_SIZE = 100
current_idx = 0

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

            # Parse Content
            content_bytes = bytes(item.content)
            soup = BeautifulSoup(content_bytes, "html.parser")

            # A. Odstranění technického balastu
            for selector in BAD_SELECTORS:
                for tag in soup.select(selector):
                    tag.decompose()

            # B. Extrakce textu s detekcí konce článku
            text_lines = []
            
            # Najdeme kořen obsahu
            content_root = soup.find(id="content") or soup.find("body") or soup
            
            # Definujeme bloky, které nás zajímají
            block_tags = ['h1', 'h2', 'h3', 'h4', 'h5', 'h6', 'p', 'li', 'dt', 'dd']
            
            # Příznak pro zastavení čtení
            stop_processing = False

            # Procházíme všechny blokové elementy v pořadí
            for tag in content_root.find_all(block_tags):
                
                # Získáme čistý text elementu
                text = tag.get_text(separator=" ", strip=True)
                if not text:
                    continue

                # LOGIKA PRO UKONČENÍ: Je to nadpis?
                if tag.name in ['h1', 'h2', 'h3', 'h4', 'h5', 'h6']:
                    # Převedeme na malá písmena pro porovnání
                    header_lower = text.lower()
                    
                    # Kontrola, zda nadpis není v seznamu STOP_HEADERS
                    # Používáme 'in', aby to chytilo i "Reference a poznámky" apod.
                    is_stop_header = any(stop_word == header_lower for stop_word in STOP_HEADERS)
                    
                    if is_stop_header:
                        stop_processing = True
                        break # Vyskočíme z for cyklu (přestaneme číst tagy)

                # Pokud jsme ještě nenarazili na stopku, přidáme řádek
                if not stop_processing:
                    text_lines.append(text)

            # Spojíme řádky
            plain_text = "\n".join(text_lines)

            # Uložení
            if not plain_text.strip():
                continue

            safe_filename = res_path.replace("/", "_").replace("\\", "_")[:200]
            file_path = os.path.join(OUTPUT_DIR, f"{safe_filename}.txt")

            with open(file_path, "w", encoding="utf-8") as f:
                f.write(plain_text)

            count += 1
            if count % 100 == 0:
                print(f"Extracted {count} articles...")

        except Exception as e:
            continue

    current_idx += BATCH_SIZE

print(f"✅ Done! Extracted {count} articles to '{OUTPUT_DIR}/'.")