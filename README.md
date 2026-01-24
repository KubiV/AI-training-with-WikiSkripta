# AI Training s WikiSkripta

Projekt pro extrakci textu z WikiSkripta ZIM souboru, přípravu datasetu a trénování LLM modelů pomocí Unsloth.

## 📁 Struktura projektu

```
AI training with WikiSkripta/
├── Extract text from zim/
│   ├── app_jsonl.py              # Export WikiSkripty do JSONL formátu s čištěním HTML
│   ├── app_txt1.py               # Export WikiSkripty do TXT souborů
│   ├── app_txt2.py               # Alternativní TXT export WikiSkripty
│   ├── app_wp_jsonl.py           # Export Wikipedie do JSONL s filtrací pomocí PetScan
│   ├── app_wp_txt.py             # Export Wikipedie do TXT s hloubkovou kategoriální analýzou
│   ├── test-zim.py               # Test a debug skript pro ZIM
│   ├── ws.zim                    # WikiSkripta offline databáze
│   ├── wikipedia_cs_all_nopic_2026-01.zim  # Wikipedie offline databáze
│   ├── petscan.wmcloud.org.csv   # Filtr z PetScan - seznam článků k exportu
│   ├── dataset_wikiskripta.jsonl          # Vyexportovaný dataset WikiSkripty
│   ├── dataset_wikiskripta_filtered.jsonl # Vyexportovaný dataset Wikipedie (filtrovaný)
│   └── requirements.txt           # Závislosti pro extrakci
│
└── LLM training unsloth/
    ├── demo.py               # Demo skript pro trénování modelu
    ├── load_dataset.py       # Skript pro načtení datasetu
    └── (další trained models/outputs)
```

## 🚀 Quick Start

### 0. Setup Python venv s pyenv (volitelné, ale doporučeno)

Pokud máš nainstalovaný [pyenv](https://github.com/pyenv/pyenv), můžeš vytvořit izolované Python prostředí:

```bash
# 1. Instalace konkrétní Python verze (např. 3.11.0)
pyenv install 3.11.8

# 2. Nastavení lokální Python verze v projektu
cd /AI\ training\ with\ WikiSkripta
pyenv local 3.11.8

# 3. Vytvoření virtual environment
python -m venv venv

# 4. Aktivace venv
source venv/bin/activate  # macOS/Linux
```

**Ověření:**
```bash
which python  # Měl by ukazovat na venv
python --version
```

### 1. Instalace závislostí

```bash
cd "Extract text from zim"
pip install -r requirements.txt
```

### 2. Extrakce textu z WikiSkripty

#### 2A. Export do JSONL (doporučeno pro trénování)

```bash
python app_jsonl.py
```

Vytvoří soubor `dataset_wikiskripta.jsonl` s následující strukturou:
```json
{"text": "Název článku\n\nObsah článku...", "source": "wikiskripta"}
{"text": "Další článek\n\n...", "source": "wikiskripta"}
```

**Konfigurace v `app_jsonl.py`:**
- `ZIM_FILE`: Cesta k `.zim` souboru (výchozí: `ws.zim`)
- `TARGET_DIR`: Cílová složka pro uložení (např. `/Volumes/USB/WIKISKRIPTA`)
- `OUTPUT_FILENAME`: Název výstupního JSONL souboru
- `LIMIT`: Počet článků k exportu (None = všechny)
- `MIN_LENGTH`: Minimální délka textu v znacích (výchozí: 200)

#### 2B. Export WikiSkripty do TXT souborů

```bash
python app_txt1.py
```

Vytvoří složku `extracted_texts/` se všemi články jako `.txt` soubory.

### 3. Test ZIM souboru

```bash
python test-zim.py
```

Ověří, že ZIM soubor je čitelný a najde články obsahující "Aorta".

## 📊 Formáty datasetu

### JSONL (doporučeno)
- **Výhody**: Vhodný pro trénování, každý řádek je jeden JSON objekt
- **Struktura**: `{"text": "...", "source": "..."}`
- **Použití**: SFTTrainer od HuggingFace/Unsloth

### TXT soubory
- **Výhody**: Jednoduchý formát, jeden soubor = jeden článek
- **Pojmenování**: Cesta z ZIM souboru převedena na platný název
- **Použití**: Vlastní scripty, exploratorní analýza

## 🛠️ Nástroje a technologie

### ZIM formát
- Offline databáze pro Wiki projekty (Wikipedie, WikiSkripta, atd.)
- Komprimovaný formát pro snadnou distribuci
- Čteno pomocí `libzim` knihovny

### PetScan
- **Web**: https://petscan.wmcloud.org
- **Použití v projektu**: Filtrování článků z Wikipedie
- **Výhody**: 
  - Přesné filtrování podle kategorií
  - Vyloučení nekvalitních článků
  - Snadný export jako CSV
- **Postup**: Nastavit filtry → Export → Uložit jako `petscan.wmcloud.org.csv` → Použít v `app_wp_jsonl.py`

### BeautifulSoup
- Parsing a čištění HTML obsahu
- Odstranění skriptů, stylů a nekvalitního HTML
- Extrakce čistého textového obsahu

## 🔧 Trénování LLM


## 📚 Reference

- [PetScan - Wikipedie filtrování](https://petscan.wmcloud.org)
- [Zimply dokumentace](https://openzim.org/)
- [libzim - Python čtení ZIM souborů](https://github.com/openzim/python-libzim)
- [BeautifulSoup - HTML parsing](https://www.crummy.com/software/BeautifulSoup/)
- [Unsloth na GitHub](https://github.com/unslothai/unsloth)
- [HuggingFace Datasets](https://huggingface.co/docs/datasets)
- [TRL - Transformers Reinforcement Learning](https://github.com/huggingface/trl)
- [ZIM WikiSKripta](https://www.wikiskripta.eu/w/Nápověda:Kiwix)

## 📄 Licence


---

**Poslední aktualizace**: Leden 2026
