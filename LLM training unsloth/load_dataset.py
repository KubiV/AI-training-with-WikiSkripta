from datasets import load_dataset

# Načtení tvého JSONL souboru
dataset = load_dataset("json", data_files="dataset_wikiskripta.jsonl", split="train")

# Teď už to můžeš poslat do Unsloth SFTTrainer
# Unsloth automaticky použije sloupec "text" pro trénink