import os
from libzim.reader import Archive
from libzim.search import Query, Searcher
from bs4 import BeautifulSoup

# --- CONFIGURATION ---
ZIM_FILE = "ws.zim"
OUTPUT_DIR = "extracted_texts"
LIMIT = 50  # Set to None for the full export (e.g., LIMIT = None)

# 1. Setup
if not os.path.exists(OUTPUT_DIR):
    os.makedirs(OUTPUT_DIR)

print(f"Loading {ZIM_FILE}...")
zim = Archive(ZIM_FILE)

# 2. Get all articles using Search (Workaround for broken ID iteration)
# Searching for "a" usually covers 99% of wiki articles. 
# If your library supports wildcard, "*" is better, but "a" is safer for basic searchers.
print("Indexing articles (searching for 'a')...")
query = Query().set_query("a") 
searcher = Searcher(zim)
search = searcher.search(query)
total_matches = search.getEstimatedMatches()
print(f"Found approximately {total_matches} entries to process.")

# 3. Iterate and Extract
count = 0
BATCH_SIZE = 100  # Process in chunks to save memory
current_idx = 0

while current_idx < total_matches:
    if LIMIT and count >= LIMIT:
        break

    # Get a batch of path strings
    results = search.getResults(current_idx, BATCH_SIZE)
    
    if not results:
        break # No more results

    for res_path in results:
        if LIMIT and count >= LIMIT:
            break

        try:
            # Fetch the entry using the path string
            entry = zim.get_entry_by_path(res_path)
            item = entry.get_item()

            # FILTER: Skip if not HTML (skip images, css, js)
            if item.mimetype != "text/html":
                continue

            # Parse Content
            content_bytes = bytes(item.content)
            soup = BeautifulSoup(content_bytes, "html.parser")

            # Remove Javascript and CSS blocks to clean up text
            for script in soup(["script", "style"]):
                script.extract()

            # Get clean text
            plain_text = soup.get_text(separator="\n", strip=True)

            # SAVE FILE
            # Sanitize path to be a valid filename (replace / with _)
            safe_filename = res_path.replace("/", "_").replace("\\", "_")
            # Truncate if filename is too long (filesystem limit)
            safe_filename = safe_filename[:200]
            
            file_path = os.path.join(OUTPUT_DIR, f"{safe_filename}.txt")

            with open(file_path, "w", encoding="utf-8") as f:
                f.write(plain_text)

            count += 1
            if count % 100 == 0:
                print(f"Extracted {count} articles...")

        except KeyError:
            # Path returned by search didn't resolve (rare sync issue)
            continue
        except Exception as e:
            print(f"Error processing {res_path}: {e}")

    current_idx += BATCH_SIZE

print(f"✅ Done! Extracted {count} articles to '{OUTPUT_DIR}/'.")