from typing import Literal
from epdb import extract_urls_from_year
from get_celex import get_celex_for_year_epdb
import requests
from pathlib import Path
from tqdm import tqdm

def download_from_urls(year: int, parse_source: Literal["eurlex_perma_url", "text_url"] = "eurlex_perma_url", form_filter: list[str]|None=None):
        
    text_urls_list = extract_urls_from_year(year, parse_source=parse_source, form_filter=form_filter)
    for document_id, text_url in tqdm(text_urls_list):
        file_path = Path(f"downloaded/{year}/{parse_source}s/{document_id}.html")
        # Check if the document has already been downloaded
        if not file_path.exists():
            file_path.parent.mkdir(parents=True, exist_ok=True)
        else:
            tqdm.write(f"Document {document_id} already downloaded from {parse_source}")
            continue
        
        # Sometimes, text_url is "". We filter for "http" since most seem to be valid URLs.
        if not text_url.startswith("http"):
            continue
        response = requests.get(text_url)
        if response.status_code != 200:
            tqdm.write(f"Failed to download {text_url}")
            continue
        try:
            with open(file_path, "w") as f:
                f.write(response.text)
        except Exception as e:
            tqdm.write(f"Failed to save {file_path}: {e}")
            continue

def download_lex(year: int, view_type: Literal["Text", "HTML", "XML", "ALL", "HIS", "PIN", "NIM", "LSU", "SUM", "CASE"] = "HTML",
                 form_filter: list[str]|None=None):
    celex_and_document_ids_list = get_celex_for_year_epdb(year, form_filter=form_filter)
    
    # example: https://eur-lex.europa.eu/legal-content/EN/TXT/?uri=CELEX:32011R1007
    base_url = "https://eur-lex.europa.eu/legal-content/EN/TXT/"
    if view_type != "Text":
        if view_type == "HTML" or view_type == "XML":
            base_url += f"{view_type}/"
        else:
            base_url = base_url.replace("/TXT/", f"/{view_type}/")
            
    for celex, document_id in tqdm(celex_and_document_ids_list):
        
        file_path = Path(f"downloaded/{year}/lex/{view_type}/{document_id}_{celex}.html")
        # Check if the document has already been downloaded
        if not file_path.exists():
            file_path.parent.mkdir(parents=True, exist_ok=True)
        else:
            tqdm.write(f"Document {document_id} (CELEX: {celex}) already downloaded from {view_type}")
            continue
        
        params = {
            "uri": f"CELEX:{celex}"
        }
        response = requests.get(base_url, params=params)
        if response.status_code != 200:
            tqdm.write(f"Failed to download {base_url} with params {params}")
            continue
        try:
            with open(file_path, "w") as f:
                f.write(response.text)
        except Exception as e:
            tqdm.write(f"Failed to save {file_path}: {e}")
            continue