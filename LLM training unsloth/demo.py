from unsloth import FastLanguageModel
from datasets import load_dataset

# 1. Načtení modelu (např. Llama-3-8b)
model, tokenizer = FastLanguageModel.from_pretrained(
    model_name = "unsloth/llama-3-8b-bnb-4bit", # nebo jiný model
    max_seq_length = 2048,
    load_in_4bit = True,
)

# 2. Načtení tvého datasetu
# "json" automaticky pozná .jsonl soubor
dataset = load_dataset("json", data_files="dataset.jsonl", split="train")

# 3. Formátování dat
# Pro Continued Pretraining nepotřebuješ složitý prompt template, 
# stačí ti sloupec "text", který jsme vytvořili.
print(dataset[0]) 
# Výstup bude: {'text': 'Název článku\n\nObsah článku...', 'source': 'wikipedia'}

# 4. Nastavení trénování (SFTTrainer)
from trl import SFTTrainer
from transformers import TrainingArguments

trainer = SFTTrainer(
    model = model,
    tokenizer = tokenizer,
    train_dataset = dataset,
    dataset_text_field = "text", # DŮLEŽITÉ: Říká trenérovi, kde je obsah
    max_seq_length = 2048,
    args = TrainingArguments(
        per_device_train_batch_size = 2,
        gradient_accumulation_steps = 4,
        warmup_steps = 5,
        max_steps = 60, # Pro test, pak zvyš
        learning_rate = 2e-4,
        fp16 = not torch.cuda.is_bf16_supported(),
        bf16 = torch.cuda.is_bf16_supported(),
        logging_steps = 1,
        output_dir = "outputs",
    ),
)

trainer.train()