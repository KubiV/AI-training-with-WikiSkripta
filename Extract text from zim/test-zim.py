from libzim.reader import Archive
from libzim.search import Query, Searcher
from bs4 import BeautifulSoup

# 1. Load the Archive
zim = Archive("ws.zim")

# 2. Define the path we know exists (from your search result)
target_path = "Aorta" 

try:
    print(f"--- Extracting: {target_path} ---")
    entry = zim.get_entry_by_path(target_path)
    item = entry.get_item()
    
    # 3. Get content (it comes as bytes, usually HTML)
    content_bytes = bytes(item.content)
    content_html = content_bytes.decode("UTF-8")
    
    # 4. Convert HTML to Plain Text
    # BeautifulSoup cleans up the tags (<p>, <div>, etc.)
    soup = BeautifulSoup(content_html, "html.parser")
    plain_text = soup.get_text(separator=" ", strip=True)
    
    print("\n--- PREVIEW (First 500 chars) ---")
    print(plain_text[:500])
    print("---------------------------------")
    
    # Optional: Save to file to check the full result
    with open("output_aorta.txt", "w", encoding="utf-8") as f:
        f.write(plain_text)
    print(f"\n✅ Success! Full text saved to 'output_aorta.txt'")

except KeyError:
    print(f"❌ Error: Path '{target_path}' not found.")
except Exception as e:
    print(f"❌ An error occurred: {e}")


# --- 2. SEARCH FIX ---
search_string = "Aorta"
print(f"--- Searching for '{search_string}' ---")

query = Query().set_query(search_string)
searcher = Searcher(zim)
search = searcher.search(query)

search_count = search.getEstimatedMatches()
print(f"Total matches found: {search_count}")

# Get first 5 results
# IMPORTANT: getResults() returns a tuple/list of PATH STRINGS
results = list(search.getResults(0, min(5, search_count)))

for res_path in results:
    # res_path is just a string, e.g., "A/Aorta"
    try:
        # We must use the string to look up the entry object
        entry = zim.get_entry_by_path(res_path)
        print(f"- Found: {res_path} (Title: {entry.title})")
        
        # Optional: Print first 50 bytes of content to verify
        # print(f"  Preview: {bytes(entry.get_item().content)[:50]}...")
        
    except KeyError:
        print(f"- Found path in search index '{res_path}', but could not retrieve entry.")