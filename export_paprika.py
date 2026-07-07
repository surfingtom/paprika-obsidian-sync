import os
import json
import zipfile
import gzip
import base64
from pathlib import Path
import re
import urllib.parse
from datetime import datetime
import uuid
import hashlib

# Default configuration (fallback values)
VAULT_DIR = Path.home() / "Documents/RecipesVault"
RECIPE_DIR = VAULT_DIR / "Recipes"
ATTACHMENT_DIR = VAULT_DIR / "Attachments"
EXPORT_PATH = Path.home() / "Desktop/obsidian_recipes.paprikarecipes"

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
        if "export_path" in config:
            EXPORT_PATH = Path(os.path.expanduser(config["export_path"]))
    except Exception as e:
        print(f"Warning: Failed to load config.json, using defaults: {e}")

def extract_section(content, heading_name):
    # Regex to capture everything under a heading up to the next markdown heading of level 1 or 2 (stops at # or ## followed by space)
    pattern = rf"##\s+{heading_name}\s*\n(.*?)(?=\n#\s|\n##\s|\Z)"
    match = re.search(pattern, content, re.DOTALL | re.IGNORECASE)
    return match.group(1).strip() if match else ""

def sanitize_filename(name):
    # Strip invalid filesystem characters
    clean = re.sub(r'[\\/*?:"<>|]', "", name).strip()
    return clean if clean else "unnamed_recipe"

def convert_wikilinks_to_paprika(text):
    def repl(match):
        target = match.group(1).split('|')[0].strip()
        name = target.split('/')[-1].strip()
        return f"[recipe:{name}]"
    return re.sub(r'\[\[(.*?)\]\]', repl, text)

def convert_md_to_paprika():
    print(f"Scanning recipes in {RECIPE_DIR}...")
    recipe_files = list(RECIPE_DIR.rglob("*.md"))
    
    recipes_to_zip = []
    current_time_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    
    for md_path in recipe_files:
        with open(md_path, 'r', encoding='utf-8') as f:
            content = f.read()
            
        # Check if it has YAML frontmatter with type: recipe
        frontmatter_match = re.match(r"^---\n(.*?)\n---", content, re.DOTALL)
        if not frontmatter_match:
            continue
            
        frontmatter_text = frontmatter_match.group(1)
        if "type: recipe" not in frontmatter_text:
            continue
            
        print(f" -> Processing: {md_path.name}")
        
        # Strip out any embedded image markdown links for clean text processing
        content_text_only = re.sub(r'!\[.*?\]\(file://.*?\)', '', content)
        
        # 1. Parse Title
        title_match = re.search(r"^#\s+(.+)$", content_text_only, re.MULTILINE)
        title = title_match.group(1).strip() if title_match else md_path.stem
        clean_title = sanitize_filename(title)
        
        # 2. Parse Description
        # Grab text between the title and the first ## heading
        body_content = content_text_only[title_match.end():] if title_match else content_text_only
        desc_match = re.match(r"\s*(.*?)(?=\n##|\Z)", body_content, re.DOTALL)
        raw_desc = desc_match.group(1).strip() if desc_match else ""
        # Remove any metadata line (Prep time | Cook time) from description
        clean_desc = re.sub(r"\*\*Prep time\*\*:.*?(?=\n\n|\Z)", "", raw_desc, flags=re.DOTALL).strip()
        
        # 3. Parse Prep/Cook/Total times, Difficulty, and Servings
        prep_match = re.search(r"\*\*Prep time\*\*:\s*([^|\n]+)", content_text_only)
        cook_match = re.search(r"\*\*Cook time\*\*:\s*([^|\n]+)", content_text_only)
        total_match = re.search(r"\*\*Total time\*\*:\s*([^|\n]+)", content_text_only)
        difficulty_match = re.search(r"\*\*Difficulty\*\*:\s*([^|\n]+)", content_text_only)
        servings_match = re.search(r"\*\*Servings\*\*:\s*([^\n]+)", content_text_only)
        
        prep_time = prep_match.group(1).strip() if prep_match else ""
        cook_time = cook_match.group(1).strip() if cook_match else ""
        total_time = total_match.group(1).strip() if total_match else ""
        difficulty = difficulty_match.group(1).strip() if difficulty_match else ""
        servings = servings_match.group(1).strip() if servings_match else ""
        
        # 4. Parse Ingredients & Directions
        ingredients_raw = extract_section(content_text_only, "Ingredients")
        directions_raw = extract_section(content_text_only, "Directions")
        
        # Clean ingredients (standardize bullet points and format subheadings, preserving indentation)
        ingredients = []
        for line in ingredients_raw.split('\n'):
            indent = len(line) - len(line.lstrip())
            indent_str = " " * indent if indent > 0 else ""
            line_stripped = line.strip()
            if not line_stripped:
                continue
            if line_stripped.startswith('#'):
                # Format markdown headers as Paprika group headers (remove # and ensure ends with :)
                header_clean = line_stripped.lstrip('#').strip()
                if not header_clean.endswith(':'):
                    header_clean += ':'
                ingredients.append(header_clean)
            else:
                line_clean = line_stripped.lstrip('*-•').strip()
                if line_clean:
                    ingredients.append(indent_str + line_clean)
        ingredients_str = "\n".join(ingredients)
        
        # Clean directions (remove numbers and format subheadings, preserving indentation)
        directions = []
        for line in directions_raw.split('\n'):
            indent = len(line) - len(line.lstrip())
            indent_str = " " * indent if indent > 0 else ""
            line_stripped = line.strip()
            if not line_stripped:
                continue
            if line_stripped.startswith('#'):
                # Format markdown headers as Paprika group headers (remove # and ensure ends with :)
                header_clean = line_stripped.lstrip('#').strip()
                if not header_clean.endswith(':'):
                    header_clean += ':'
                directions.append(header_clean)
            else:
                line_clean = re.sub(r'^\d+[\.\)]\s*', '', line_stripped).strip()
                if line_clean:
                    directions.append(indent_str + line_clean)
        directions_str = "\n\n".join(directions)
        
        # Convert Obsidian wikilinks to Paprika recipe links
        clean_desc = convert_wikilinks_to_paprika(clean_desc)
        ingredients_str = convert_wikilinks_to_paprika(ingredients_str)
        directions_str = convert_wikilinks_to_paprika(directions_str)
        
        # 5. Extract Tags / Categories
        tags = re.findall(r"-\s*personal/recipes/([a-z0-9_-]+)", frontmatter_text)
        categories = [t.replace('-', ' ').title() for t in tags]
        
        # 6. Process Photo
        # Search for embedded image using absolute file path
        img_match = re.search(r"!\[.*?\]\(file://(.*?)\)", content)
        photo_data_b64 = None
        photo_name = None
        
        if img_match:
            # URL decode the image file path
            img_url_path = urllib.parse.unquote(img_match.group(1))
            img_path = Path(img_url_path)
            
            if img_path.exists():
                try:
                    with open(img_path, 'rb') as img_f:
                        img_bytes = img_f.read()
                    photo_data_b64 = base64.b64encode(img_bytes).decode('utf-8')
                    photo_name = img_path.name.split('_')[-1] # extract original filename
                except Exception as e:
                    print(f"      Warning: Could not read image {img_path}: {e}")
            else:
                print(f"      Warning: Image path does not exist: {img_path}")
                
        # Generate a standard UUID (8-4-4-4-12 uppercase string with hyphens)
        # We use uuid5 with a DNS namespace and the recipe title to keep it deterministic
        recipe_uid = str(uuid.uuid5(uuid.NAMESPACE_DNS, title)).upper()
        
        # Create Paprika JSON payload with ALL standard keys from the official schema
        paprika_recipe = {
            "photo_large": None,
            "total_time": total_time,
            "image_url": None,
            "created": current_time_str,
            "ingredients": ingredients_str,
            "prep_time": prep_time,
            "photo_data": photo_data_b64,
            "uid": recipe_uid,
            "cook_time": cook_time,
            "name": title,
            "source_url": "",
            "hash": "",
            "photo_hash": None,
            "categories": categories,
            "photo": photo_name,
            "photos": [],
            "nutritional_info": "",
            "difficulty": difficulty,
            "notes": "",
            "servings": servings,
            "rating": 0,
            "description": clean_desc,
            "directions": directions_str,
            "source": ""
        }
        
        # Calculate SHA-256 hash of the JSON string to ensure data integrity
        # Using sorted keys and no unnecessary whitespaces (separators without space)
        recipe_json_str = json.dumps(paprika_recipe, sort_keys=True, separators=(',', ':'))
        recipe_hash = hashlib.sha256(recipe_json_str.encode('utf-8')).hexdigest().upper()
        paprika_recipe["hash"] = recipe_hash
        
        recipes_to_zip.append((clean_title, paprika_recipe))
        
    if not recipes_to_zip:
        print("No recipes found to export.")
        return
        
    # Write to the .paprikarecipes zip package using standard ZIP_DEFLATED
    # and turn off allowZip64 to guarantee maximum compatibility with older/mobile zip parsers
    print(f"Writing database to: {EXPORT_PATH}")
    with zipfile.ZipFile(EXPORT_PATH, 'w', compression=zipfile.ZIP_DEFLATED, allowZip64=False) as zip_db:
        for clean_title, recipe_json in recipes_to_zip:
            # Gzip compress the JSON string
            json_bytes = json.dumps(recipe_json).encode('utf-8')
            gzipped_content = gzip.compress(json_bytes)
            
            # The inner filename must end with .paprikarecipe
            inner_filename = f"{clean_title}.paprikarecipe"
            zip_db.writestr(inner_filename, gzipped_content)
            
    print(f"\n🎉 Successfully compiled {len(recipes_to_zip)} recipes into {EXPORT_PATH.name} on your Desktop!")

if __name__ == "__main__":
    convert_md_to_paprika()
