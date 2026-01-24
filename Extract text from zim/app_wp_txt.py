import os
import gc
import sys
from urllib.parse import unquote, quote
from libzim.reader import Archive
from libzim.search import Query, Searcher
from bs4 import BeautifulSoup
from collections import deque

# --- CONFIGURATION ---
ZIM_FILE = "wikipedia_cs_all_nopic_2026-01.zim"
OUTPUT_DIR = "extracted_texts_med_bio_full"
LIMIT_EXPORT = None 
MAX_DEPTH = 3 

# Cílové kategorie
TARGET_PAGES = [
    "Kategorie:Lékařské obory",
    "Kategorie:Biochemie",
    "Kategorie:Organická chemie"
]

EXCLUDED_NAMESPACES_STRINGS = [
    "Diskuse:", "Wikipedie:", "Soubor:", "Šablona:", 
    "Nápověda:", "MediaWiki:", "Special:", "Hlavní_strana", 
    "Portál:", "Rejstřík:"
]

BAD_SELECTORS = [
    "script", "style", "noscript", ".mw-footer", "#footer",
    "#mw-navigation", ".mw-jump-link", "#catlinks", ".printfooter",
    ".noprint", ".ambox", ".mw-editsection", ".navbox", ".hatnote", 
    ".metadata", ".reference", ".reflist", "table.ambox", ".infobox"
]

STOP_HEADERS = [
    "odkazy", "externí odkazy", "související články",
    "použitá literatura", "literatura", "reference", "poznámky"
]

# --- SETUP ---
if not os.path.exists(OUTPUT_DIR):
    os.makedirs(OUTPUT_DIR)

print(f"Loading {ZIM_FILE}...")
if not os.path.exists(ZIM_FILE):
    print(f"❌ CHYBA: Soubor {ZIM_FILE} nebyl nalezen!")
    sys.exit(1)

zim = Archive(ZIM_FILE)
searcher = Searcher(zim)

unique_article_paths = set()
visited_paths = set()

# --- HELPER FUNCTIONS ---

def get_zim_path_exact_or_search(title):
    # 1. Zkusíme přímou konstrukci cesty
    title_normalized = title.replace(" ", "_")
    
    candidates = [
        f"A/{title_normalized}",         # Standardní
        f"A/{quote(title_normalized)}"   # URL encoded
    ]

    for candidate in candidates:
        try:
            zim.get_entry_by_path(candidate)
            return candidate
        except Exception:
            continue

    # 2. Search fallback
    print(f"   ⚠️ Přímá cesta pro '{title}' nenalezena, zkouším fulltext search...")
    try:
        query = Query().set_query(title)
        search = searcher.search(query)
        results = list(search.getResults(0, 10))
        
        if results:
            first_result = results[0]
            if isinstance(first_result, str):
                return first_result
            elif hasattr(first_result, 'getPath'):
                return first_result.getPath()
            else:
                return str(first_result)
    except Exception as e:
        print(f"   ❌ Chyba při vyhledávání: {e}")
    
    return None

def normalize_href_to_zim_path(raw_href):
    if not raw_href: return None
    href = raw_href.split("#")[0]
    if not href: return None

    if href.startswith("A/"):
        return href
    elif href.startswith("/A/"):
        return href[1:]
    else:
        if ":" in href and not href.startswith("http"):
             return f"A/{href}"
        elif not href.startswith("http") and not href.startswith("//"):
             return f"A/{href}"
    return None

# ==========================================
# FÁZE 1: CRAWLING (BFS)
# ==========================================
print(f"\n--- FÁZE 1: Prohledávání kategorií (Max hloubka: {MAX_DEPTH}) ---")

queue = deque()

for start_page in TARGET_PAGES:
    path = get_zim_path_exact_or_search(start_page)
    if path:
        print(f"✅ Startuji z: {path}")
        queue.append((path, 0))
        visited_paths.add(path)
    else:
        print(f"❌ Startovní stránka nenalezena: {start_page}")

processed_count = 0

while queue:
    current_path, depth = queue.popleft()
    processed_count += 1
    
    if processed_count % 20 == 0:
        print(f"  Procházím: {processed_count} | Fronta: {len(queue)} | Nalezeno článků: {len(unique_article_paths)}", end="\r")

    try:
        # Zde taky musíme být opatrní při načítání pro crawling
        entry = None
        # Zkusíme načíst jak encoded, tak decoded
        try:
            entry = zim.get_entry_by_path(current_path)
        except:
            try:
                entry = zim.get_entry_by_path(unquote(current_path))
            except:
                continue # Skip if completely fail
        
        item = entry.get_item()
        content = bytes(item.content)
        
        soup = BeautifulSoup(content, "lxml")
        main_content = soup.find(id="mw-content-text") or soup.find("body")
        
        if main_content:
            links = main_content.find_all("a", href=True)
            for link in links:
                raw_href = link['href']
                full_path = normalize_href_to_zim_path(raw_href)
                
                if not full_path: continue

                path_title = full_path.replace("A/", "", 1)
                decoded_title = unquote(path_title)

                if "Kategorie:" in decoded_title:
                    if depth < MAX_DEPTH:
                        if full_path not in visited_paths:
                            visited_paths.add(full_path)
                            queue.append((full_path, depth + 1))
                else:
                    is_excluded = any(ex in decoded_title for ex in EXCLUDED_NAMESPACES_STRINGS)
                    if not is_excluded:
                        unique_article_paths.add(full_path)
        soup.decompose()
    except Exception as e:
        pass

print(f"\n\n--- Crawling dokončen ---")
print(f"Prošlo se kategorií: {processed_count}")
print(f"Nalezeno unikátních článků k extrakci: {len(unique_article_paths)}")

# ==========================================
# FÁZE 2: EXTRAKCE TEXTU (S OPRAVOU)
# ==========================================
print("\n--- FÁZE 2: Ukládání textů ---")

saved_count = 0
skipped_count = 0
errors = 0
sorted_paths = sorted(list(unique_article_paths))

for i, path in enumerate(sorted_paths):
    if LIMIT_EXPORT and saved_count >= LIMIT_EXPORT:
        break

    entry = None
    used_path = path
    
    # --- OPRAVA: Zkoušíme různé varianty cesty ---
    candidates = [path, unquote(path)]
    
    for candidate in candidates:
        try:
            entry = zim.get_entry_by_path(candidate)
            used_path = candidate
            break # Našli jsme funkční cestu
        except Exception:
            continue
            
    if entry is None:
        print(f"❌ Error: Cannot find entry for '{path}' (tried decoded too)")
        errors += 1
        continue
    # ---------------------------------------------

    try:
        item = entry.get_item()

        if item.mimetype != "text/html":
            continue

        content = bytes(item.content)
        soup = BeautifulSoup(content, "lxml")

        # Čištění
        for selector in BAD_SELECTORS:
            for tag in soup.select(selector):
                tag.decompose()

        # Extrakce
        text_lines = []
        
        # Nadpis (bereme z dekódované cesty, pokud v HTML není H1)
        h1 = soup.find("h1")
        if h1:
            title_text = h1.get_text(strip=True)
        else:
            title_text = unquote(used_path.replace("A/", ""))
            
        text_lines.append(title_text)
        text_lines.append("=" * len(title_text))
        text_lines.append("")

        content_root = soup.find(id="mw-content-text") or soup.find("body")
        
        if content_root:
            for elem in content_root.find_all(['p', 'h2', 'h3', 'h4', 'ul', 'ol', 'dl']):
                text = elem.get_text(separator=" ", strip=True)
                if not text: continue

                if elem.name.startswith('h'):
                    if text.lower() in STOP_HEADERS:
                        break
                    text_lines.append(f"\n--- {text} ---")
                else:
                    text_lines.append(text)

        final_text = "\n".join(text_lines)

        # Uložení
        if len(final_text) > 200:
            filename_clean = unquote(path.replace("A/", ""))
            safe_filename = "".join([c if c.isalnum() or c in (' ', '-', '_') else '' for c in filename_clean])
            safe_filename = safe_filename.strip().replace(" ", "_")[:100]
            
            if not safe_filename:
                safe_filename = f"article_{i}"

            out_path = os.path.join(OUTPUT_DIR, f"{safe_filename}.txt")
            
            with open(out_path, "w", encoding="utf-8") as f:
                f.write(final_text)
            
            saved_count += 1
        else:
            skipped_count += 1

        soup.decompose()

    except Exception as e:
        print(f"Error processing {path}: {e}")
        errors += 1

    if i % 50 == 0:
        print(f"Postup: {i}/{len(sorted_paths)} | Uloženo: {saved_count} | Přeskočeno: {skipped_count} | Errors: {errors}", end="\r")
        gc.collect()

print(f"\n\n✅ HOTOVO! Uloženo {saved_count} článků do složky '{OUTPUT_DIR}'.")