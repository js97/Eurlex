from typing import Literal
import requests
import json
import os
from pathlib import Path
from tqdm import tqdm

def make_request(url, method, data=None, headers=None, params=None) -> requests.Response:
    if method == "GET":
        response = requests.get(url, headers=headers, params=params)
    elif method == "POST":
        response = requests.post(url, data=data, headers=headers, params=params)
    elif method == "PUT":
        response = requests.put(url, data=data, headers=headers, params=params)
    elif method == "DELETE":
        response = requests.delete(url, headers=headers, params=params)
    else:
        raise ValueError(f"Invalid method: {method}")
    return response

def get_response_json(response: requests.Response) -> dict:
    return response.json()

def get_response_status_code(response: requests.Response) -> int:
    return response.status_code

BASE_URL = "http://api.epdb.eu/"
ENDPOINTS = {
    "EURLEX": {
        "url": "eurlex/", 
        "sub_endpoints": {
            "document": "document/",
            "year": "year/",
        }
    },
    "PRELEX": {
        "url": "prelex/", 
        "sub_endpoints": {
            "document": "document/",
        }
    },
    "COUNCIL": {
        "url": "council/", 
        "sub_endpoints": {
            "document": "document/",
        }
    },
    "EUROPARL": "itsyourparliament.eu/api/",
}

example = "http://api.epdb.eu/eurlex/document/?id=228100"

def get_eurlex_document(document_id: str) -> requests.Response:
    url = f"{BASE_URL}{ENDPOINTS['EURLEX']['url']}{ENDPOINTS['EURLEX']['sub_endpoints']['document']}"
    payload = { "id": document_id }
    response = make_request(url, "GET", params=payload)
    return response

def get_eurlex_year(year: str) -> requests.Response:
    url = f"{BASE_URL}{ENDPOINTS['EURLEX']['url']}{ENDPOINTS['EURLEX']['sub_endpoints']['year']}"
    payload = { "y": year }
    response = make_request(url, "GET", params=payload)
    return response

def get_prelex_document(document_id: str) -> requests.Response:
    url = f"{BASE_URL}{ENDPOINTS['PRELEX']['url']}{ENDPOINTS['PRELEX']['sub_endpoints']['document']}"
    payload = { "id": document_id }
    response = make_request(url, "GET", params=payload)
    return response

def save_response_to_file(response: requests.Response, file_path: str) -> None:
    with open(file_path, "w") as file:
        json.dump(get_response_json(response), file, indent=4)
        
type CacheResponse = tuple[dict|None, requests.Response|None]

def make_cached_request_year(year: str) -> CacheResponse:
    cache_file_path = Path(f"cache/eurlex_year_{year}.json")
    
    if cache_file_path.exists():
        with open(cache_file_path, "r") as file:
            return json.load(file), None
    else:
        cache_file_path.parent.mkdir(parents=True, exist_ok=True)
        
    response = get_eurlex_year(year)
    try:
        save_response_to_file(response, cache_file_path)
        print(f"Response saved to {cache_file_path}")
    except Exception as e:
        print(f"Error saving response to {cache_file_path}: {e}")
        
    try:
        json_data = get_response_json(response)
        return json_data, response
    except Exception as e:
        print(f"Error parsing json from {cache_file_path}: {e}")
        return None, response
    
def filter_json_data(json_data: dict, form_filter: list[str]|None=["regulation"]) -> dict:
    if form_filter is None:
        return json_data
    
    filtered_json_data = {}
    for document_id, document_data in json_data.items():
        if "form" in document_data and document_data["form"].lower() in form_filter:
            filtered_json_data[document_id] = document_data
    return filtered_json_data
    
def get_available_years(output_format: Literal["list", "dict"] = "list", cache: bool = True) -> list[str] | dict[str, str]:
    if cache:
        cache_file_path = Path(f"cache/eurlex_years.json")
        if cache_file_path.exists():
            with open(cache_file_path, "r") as file:
                json_data: dict[str, str] = json.load(file)
                if output_format == "list":
                    return list(json_data.keys())
                elif output_format == "dict":
                    return json_data
                else:
                    raise ValueError(f"Invalid output format: {output_format}")
        else:
            cache_file_path.parent.mkdir(parents=True, exist_ok=True)
            
    url = f"{BASE_URL}{ENDPOINTS['EURLEX']['url']}{ENDPOINTS['EURLEX']['sub_endpoints']['year']}"
    response = make_request(url, "GET")
    json_data = get_response_json(response)
    if cache:
        with open(cache_file_path, "w") as file:
            json.dump(json_data, file, indent=4)
        print(f"Response saved to {cache_file_path}")
    if output_format == "list":
        return list(json_data.keys())
    elif output_format == "dict":
        return json_data
    else:
        raise ValueError(f"Invalid output format: {output_format}")
    
def get_documents_from_all_years() -> tuple[list[dict|None], list[requests.Response|None]]:
    years = get_available_years(output_format="list", cache=True)
    documents = []
    responses = []
    for year in tqdm(years):
        tqdm.write(f"Processing year: {year}")
        json_data, response = make_cached_request_year(year)
        documents.append(json_data)
        responses.append(response)
        tqdm.write(f"Done processing year: {year}")
    return documents, responses
        
# Only years between 1949 and 2013 were available
# Manually trying to get the years from 2014 to 2025:
def get_documents_from_years_manually(start_year: int = 2014, end_year: int = 2025) -> tuple[list[dict|None], list[requests.Response|None]]:
    documents = []
    responses = []
    for year in tqdm(range(start_year, end_year + 1)):
        tqdm.write(f"Processing year: {year}")
        json_data, response = make_cached_request_year(str(year))
        documents.append(json_data)
        responses.append(response)
        tqdm.write(f"Done processing year: {year}")
    return documents, responses

def get_all_form_types_from_all_years() -> set[str]:
    documents, responses = get_documents_from_all_years()
    form_types = []
    counts = {}
    for document in documents:
        for document_id, document_data in document.items():
            if "form" in document_data:
                form_types.append(document_data["form"])
                counts[document_data["form"]] = counts.get(document_data["form"], 0) + 1
                
    return set(form_types), counts

def extract_urls_from_year(year: int, parse_source: Literal["eurlex_perma_url", "text_url"] = "eurlex_perma_url", form_filter: list[str]=None) -> list[tuple[str, str]]:
    json_data, _ = make_cached_request_year(str(year))
    if form_filter is not None:
        json_data = filter_json_data(json_data, form_filter)
    urls_list: list[tuple[str, str]] = []
    for document_id, document_data in json_data.items():
        # if "form" in document_data and "text_url" in document_data:
            # if document_data["form"] == "Regulation":
        if parse_source in document_data:
            url = document_data[parse_source]
            urls_list.append((document_id, url))
    return urls_list

