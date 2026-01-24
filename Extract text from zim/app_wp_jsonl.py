import os
import json
import re
import csv
from libzim.reader import Archive
from bs4 import BeautifulSoup

# --- CONFIGURATION ---
# 1. Zdrojový soubor ZIM (PŘIDÁNA KONCOVKA .zim)
# Ujistěte se, že tento soubor leží ve stejné složce jako skript, 
# nebo zadejte celou cestu (např. "/Users/jakubvavra/Downloads/wikipedia...zim")
ZIM_FILE = "wikipedia_cs_all_nopic_2026-01.zim" 

# 2. Cesta k CSV souboru z PetScan - https://petscan.wmcloud.org
CSV_FILE = "petscan.wmcloud.org.csv"

# 3. Nastavení cílového adresáře
TARGET_DIR = "/Users/jakubvavra/Desktop/AI training with WikiSkripta/Extract text from zim" 
OUTPUT_FILENAME = "dataset_wikipedia_filtered.jsonl"

MIN_LENGTH = 20  # Ignorovat krátké texty

# --- VALIDATION & SETUP ---
OUTPUT_FILE = os.path.join(TARGET_DIR, OUTPUT_FILENAME)

# Kontrola cílového adresáře
if not os.path.exists(TARGET_DIR):
    print(f"❌ CHYBA: Cílový adresář '{TARGET_DIR}' neexistuje!")
    exit(1)

# Kontrola CSV souboru
if not os.path.exists(CSV_FILE):
    print(f"❌ CHYBA: CSV soubor '{CSV_FILE}' nebyl nalezen!")
    exit(1)

# NOVÁ KONTROLA: Existuje ZIM soubor?
if not os.path.exists(ZIM_FILE):
    print(f"❌ CHYBA: ZIM soubor nebyl nalezen!")
    print(f"   Hledal jsem zde: {os.path.abspath(ZIM_FILE)}")
    print("   -> Zkontrolujte název souboru (chybí .zim?) nebo zadejte plnou cestu.")
    exit(1)

print(f"📂 Výstup bude uložen do: {OUTPUT_FILE}")

# ... zbytek skriptu pokračuje stejně ...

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

# --- HELPER FUNCTION ---
def clean_whitespace(text):
    text = re.sub(r'\n\s*\n', '\n\n', text) 
    lines = [line.strip() for line in text.split('\n')]
    return "\n".join(filter(None, lines))

# --- ITERATE AND EXTRACT ---
count = 0
not_found_count = 0

print(f"Načítám seznam článků z {CSV_FILE}...")

# Otevřeme výstupní soubor
with open(OUTPUT_FILE, "w", encoding="utf-8", buffering=10*1024*1024) as f_out:
    # Otevřeme vstupní CSV
    with open(CSV_FILE, "r", encoding="utf-8") as f_csv:
        # PetScan CSV má hlavičku a používá uvozovky, DictReader to zvládne automaticky
        csv_reader = csv.DictReader(f_csv)
        
        for row in csv_reader:
            original_title = row.get("title")
            
            if not original_title:
                continue

            # 1. Příprava cesty v ZIM souboru
            # Většina článků v ZIM je pod prefixem "A/"
            # PetScan title obvykle odpovídá URL (má podtržítka místo mezer), 
            # ale pro jistotu nahradíme mezery podtržítky.
            zim_path = f"A/{original_title.replace(' ', '_')}"

            try:
                # 2. Pokus o načtení článku přímo podle cesty
                try:
                    entry = zim.get_entry_by_path(zim_path)
                except KeyError:
                    # Pokud se nenajde pod 'A/', zkusíme bez prefixu (vzácné, ale možné)
                    try:
                        entry = zim.get_entry_by_path(original_title)
                    except KeyError:
                        # print(f"⚠️ Nenalezeno v ZIM: {original_title}")
                        not_found_count += 1
                        continue

                item = entry.get_item()

                if item.mimetype != "text/html":
                    continue
                
                # Pokud je článek přesměrování (redirect), přeskočíme ho nebo vyřešíme
                if entry.is_redirect:
                    # Volitelně: dalo by se sledovat redirect, ale pro jednoduchost přeskakujeme
                    continue

                content_bytes = bytes(item.content)
                soup = BeautifulSoup(content_bytes, "html.parser")

                # Získání titulku z HTML (čistší než z URL)
                page_title = soup.title.string if soup.title else original_title
                if " - Wikipedia" in page_title:
                    page_title = page_title.replace(" - Wikipedia", "")

                # Čištění HTML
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
                    "title": page_title,
                    "text": f"{page_title}\n\n{final_body}"
                }

                f_out.write(json.dumps(json_record, ensure_ascii=False) + "\n")

                count += 1
                if count % 100 == 0:
                    print(f"Extracted {count} articles...")

            except Exception as e:
                print(f"Error processing {original_title}: {e}")
                continue

print(f"✅ Hotovo! Uloženo {count} článků do '{OUTPUT_FILE}'.")
print(f"⚠️ {not_found_count} článků ze seznamu nebylo v ZIM souboru nalezeno.")