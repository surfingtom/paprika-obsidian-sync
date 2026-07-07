import os
import json
import zipfile
import gzip
import base64
from pathlib import Path
import re
import urllib.parse

# Default configuration (fallback values)
VAULT_DIR = Path.home() / "Documents/RecipesVault"
RECIPE_DIR = VAULT_DIR / "Recipes"
ATTACHMENT_DIR = VAULT_DIR / "Attachments"

# Load local configuration if config.json exists
CONFIG_FILE = Path(__file__).parent / "config.json"
if CONFIG_FILE.exists():
    try:
        with open(CONFIG_FILE, 'r', encoding='utf-8') as f:
            config = json.load(f)
        if "vault_dir" in config:
            VAULT_DIR = Path(os.path.expanduser(config["vault_dir"]))
        if "recipe_dir" in config:
            RECIPE_DIR = VAULT_DIR / config["recipe_dir"]
        if "attachment_dir" in config:
            ATTACHMENT_DIR = VAULT_DIR / config["attachment_dir"]
    except Exception as e:
        print(f"Warning: Failed to load config.json, using defaults: {e}")

# Ensure directories exist
RECIPE_DIR.mkdir(parents=True, exist_ok=True)
ATTACHMENT_DIR.mkdir(parents=True, exist_ok=True)

def sanitize_filename(name):
    # Strip invalid filesystem characters
    clean = re.sub(r'[\\/*?:"<>|]', "", name).strip()
    return clean if clean else "unnamed_recipe"

def convert_paprika_to_wikilinks(text):
    if not text:
        return ""
    return re.sub(r'\[recipe:(.*?)\]', r'[[\1]]', text)

def convert_paprika_export(zip_path):
    print(f"Opening Paprika export: {zip_path}")
    
    with zipfile.ZipFile(zip_path, 'r') as archive:
        # Loop through all files in the export
        for filename in archive.namelist():
            if filename.endswith('.paprikarecipe'):
                # Read raw gzipped data
                with archive.open(filename) as compressed_file:
                    gzipped_data = compressed_file.read()
                    
                # Decompress the gzip data to get the JSON string
                try:
                    json_data = gzip.decompress(gzipped_data).decode('utf-8')
                    recipe_data = json.loads(json_data)
                except Exception as e:
                    print(f"Error decompressing/parsing JSON in {filename}: {e}")
                    continue
                
                title = recipe_data.get('name', 'Untitled Recipe')
                clean_title = sanitize_filename(title)
                
                # Process tags/categories
                categories = recipe_data.get('categories', [])
                tags = ["personal/recipes"]
                for cat in categories:
                    tag_slug = cat.lower().strip().replace(' ', '-')
                    tag_slug = re.sub(r'[^a-z0-9_-]', '', tag_slug)
                    if tag_slug:
                        tags.append(f"personal/recipes/{tag_slug}")
                
                # Formulate frontmatter
                md_content = "---\ntype: recipe\ntags:\n"
                for tag in tags:
                    md_content += f"  - {tag}\n"
                md_content += "---\n\n"
                
                md_content += f"# {title}\n\n"
                
                # Prep/Cook/Total times
                prep = recipe_data.get('prep_time')
                cook = recipe_data.get('cook_time')
                servings = recipe_data.get('servings')
                
                meta = []
                if prep: meta.append(f"**Prep time**: {prep}")
                if cook: meta.append(f"**Cook time**: {cook}")
                if servings: meta.append(f"**Servings**: {servings}")
                if meta:
                    md_content += " | ".join(meta) + "\n\n"
                    
                # Description
                desc = convert_paprika_to_wikilinks(recipe_data.get('description'))
                if desc:
                    md_content += f"{desc.strip()}\n\n"
                    
                # Ingredients
                md_content += "## Ingredients\n"
                ingredients = convert_paprika_to_wikilinks(recipe_data.get('ingredients', '')).strip().split('\n')
                for ing in ingredients:
                    if ing.strip():
                        # Standardize ingredient bullet points
                        line = ing.strip().lstrip('*-•').strip()
                        md_content += f"* {line}\n"
                md_content += "\n"
                
                # Directions
                md_content += "## Directions\n"
                directions = convert_paprika_to_wikilinks(recipe_data.get('directions', '')).strip().split('\n')
                step = 1
                for step_text in directions:
                    if step_text.strip():
                        # Clean leading step numbers if they already exist
                        line = step_text.strip().lstrip('0123456789.-*• ').strip()
                        md_content += f"{step}. {line}\n"
                        step += 1
                
                # Process Photo (Paprika encodes photos as base64 in photo_data)
                photo_data_b64 = recipe_data.get('photo_data')
                photo_name = recipe_data.get('photo')
                
                if photo_data_b64 and photo_name:
                    try:
                        # Decode base64 image data
                        photo_bytes = base64.b64decode(photo_data_b64)
                        safe_photo_name = f"paprika_{recipe_data.get('uid')}_{photo_name}"
                        photo_path = ATTACHMENT_DIR / safe_photo_name
                        
                        with open(photo_path, 'wb') as img_f:
                            img_f.write(photo_bytes)
                        
                        # URL encode spaces/special characters in the file path for valid markdown linking
                        quoted_photo_path = urllib.parse.quote(photo_path.as_posix(), safe='/')
                        
                        # Embed photo using standard absolute path markdown
                        md_content += f"\n\n![{title}](file://{quoted_photo_path})\n"
                    except Exception as e:
                        print(f"Error extracting photo for {title}: {e}")
                    
                # Write note
                note_path = RECIPE_DIR / f"{clean_title}.md"
                with open(note_path, 'w', encoding='utf-8') as note_f:
                    note_f.write(md_content)
                    
                print(f" -> Converted: {title}")

if __name__ == "__main__":
    # Specify the path to your exported .paprikarecipes database
    export_file = Path.home() / "Desktop/paprika_recipes.paprikarecipes"
    if export_file.exists():
        convert_paprika_export(export_file)
        print("\n🎉 All recipes converted successfully!")
    else:
        print(f"Please place your exported database at: {export_file}")
