# Paprika & Obsidian Recipe Sync Tooling

[![Python 3](https://img.shields.shields.shields.io/badge/python-3-blue.svg)](https://www.python.org/)
[![Obsidian](https://img.shields.shields.shields.io/badge/Obsidian-v1.0+-purple.svg)](https://obsidian.md/)
[![Paprika](https://img.shields.shields.shields.io/badge/Paprika-Recipe%20Manager-orange.svg)](https://www.paprikaapp.com/)
[![License: MIT](https://img.shields.shields.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

A lightweight collection of Python utilities designed to import, export, and sync recipes between **Obsidian** (Markdown notes) and **Paprika Recipe Manager** (`.paprikarecipes` database format). 

This sync utility bridges the gap between Obsidian's powerful knowledge-base structure and Paprika's active kitchen companion UI, resolving data-validation rules and layout quirks automatically.

---

## ✨ Key Features

*   **🔗 Cross-App Hyperlink Translation**: Automatically converts standard Obsidian wikilinks (e.g. `[[Clumpy Oat Crumble Topping]]` or `[[Sourdough/Sourdough Pizza Base|Pizza Base]]`) into Paprika's native cross-recipe links (`[recipe:Clumpy Oat Crumble Topping]`) during export, and translates them back to wikilinks during import.
*   **📂 Group/Section Headers**: Translates Markdown subheadings (e.g. `### Sponge Stage`) into Paprika's native bold group dividers (by stripping leading `#` markers and appending trailing colons `:`).
*   **⏱️ Timing & Difficulty Metadata**: Parses and syncs `Prep time`, `Cook time`, `Total time`, `Difficulty` (e.g., *Easy*, *Medium*, *Hard*), and `Servings` into Paprika's native metadata cards.
*   **📐 Spacious Indentation**: Joins steps using double-newline (`\n\n`) spacing for enhanced readability in the kitchen. Calculates and preserves leading space indentations, allowing lettered sub-steps (e.g. `a)`, `b)`) or bullet points (`-`) to remain nested.
*   **📸 Base64 Image Extraction**: Extracts embedded base64 photos from Paprika's database, writes them to your Obsidian attachments folder, and URL-escapes the local markdown paths to prevent broken links.
*   **🔒 Strict Database Validation**: 
    *   Generates deterministic, RFC 4122 compliant uppercase UUID strings (`uid`) with correct hyphen formatting.
    *   Calculates SHA-256 data integrity hashes (`hash`) on the serialized JSON payload.
    *   Creates standard 32-bit ZIP archives without ZIP64 headers to guarantee compatibility with mobile and tablet zip decoders.

---

## 🚀 Setup & Configuration

Both scripts use Python's standard libraries (`os`, `json`, `zipfile`, `gzip`, `base64`, `pathlib`, `re`, `urllib.parse`, `datetime`, `uuid`, `hashlib`), meaning **no external libraries are required** (no `pip install`).

### 1. Configure File Paths
The scripts look for a `config.json` file in the same directory to load your custom paths. This config file is listed in `.gitignore` so your personal directory paths are never committed to git.

To set it up:
1. Copy the example configuration:
   ```bash
   cp config.json.example config.json
   ```
2. Open `config.json` and customize the paths to match your system:
   ```json
   {
     "vault_dir": "~/Documents/MyObsidianVault",
     "recipe_dir": "Recipes",
     "attachment_dir": "Attachments",
     "export_path": "~/Desktop/obsidian_recipes.paprikarecipes"
   }
   ```

---

## 📖 How to Run

### Export (Obsidian ➔ Paprika)
To compile all Markdown recipes in your vault into a `.paprikarecipes` database on your Desktop:
```bash
python3 export_paprika.py
```
Open **Paprika**, go to **Settings > Import**, choose **Paprika Recipe Database (.paprikarecipes)**, and select the generated `obsidian_recipes.paprikarecipes` file.

### Import (Paprika ➔ Obsidian)
Export your Paprika database as a `.paprikarecipes` archive, place it on your Desktop, rename it to `paprika_recipes.paprikarecipes`, and run:
```bash
python3 import_paprika.py
```
The script will write out clean, categorized Markdown files directly to your configured recipe directory.

---

## 📝 Markdown Formatting Guide
For the cleanest import results, lay out your Obsidian recipe notes like this:

```markdown
---
type: recipe
tags:
  - personal/recipes/dessert
  - personal/recipes/baking
---

# Recipe Title

**Prep time**: 15 mins | **Cook time**: 40 mins | **Total time**: 55 mins | **Difficulty**: Easy | **Servings**: Serves 4

Description goes here.

## Ingredients

### Group Header 1
* 100g Ingredient A
* 200g Ingredient B

### Group Header 2
* 1 tbsp Ingredient C

## Directions

### Step 1: Prep Stage
1. Do this action first.
2. Do this action second.

### Step 2: Assemble
3. Gather the elements:
   a) Combine group 1.
   b) Combine group 2.
4. Final bake step.

![Recipe Image](file:///absolute/path/to/Attachments/filename.jpg)
```

---

## 📄 License
This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.
