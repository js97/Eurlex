from typing import Literal
from urllib.parse import quote
import requests
from zeep import Client
from epdb import extract_urls_from_year

# SPARQL query to get all regulations for the year
query_template = """
PREFIX dc: <http://purl.org/dc/elements/1.1/>
SELECT ?celex ?title
WHERE {{
  ?s dc:identifier ?celex .
  FILTER(STRSTARTS(?celex, "3{year}R")) .
  OPTIONAL {{ ?s dc:title ?title . }}
}}
LIMIT 100
"""
url = "https://publications.europa.eu/webapi/rdf/sparql"

def get_celex_for_year(year: int) -> list[dict]:
    query = query_template.format(year=year)
    encoded_query = quote(query)
    params = {
        "query": encoded_query,
        "format": "json",
    }
    response = requests.get(url, params=params)
    data = response.json()
    return data["results"]["bindings"]

wsdl = "https://eur-lex.europa.eu/EURLexWebService?wsdl"
client = Client(wsdl=wsdl)

def list_operations():
    for service in client.wsdl.services.values():
        for port in service.ports.values():
            operations = sorted(port.binding._operations.keys())
            print(operations)

def get_celex_for_year_zeep(year: int) -> list[dict]:
    search_request_json: dict = {
        'search_request': {
            'query': f"REGULATION AND YEAR={year}",
            'lang': 'EN',
            'startIndex': 0,
            'maxResults': 100,
        }
    }
    response = client.service.doQuery(search_request_json)
    celex_and_titles_list: list[tuple[str, str]] = []
    for item in response['results']['document']:
        celex = item['celex']
        title = item['title']['text']
        celex_and_titles_list.append((celex, title))
    return celex_and_titles_list

def get_celex_for_year_epdb(year: int, parse_source: Literal["eurlex_perma_url", "text_url"] = "eurlex_perma_url", form_filter: list[str]=None) -> list[tuple[str, str]]:
    urls_list = extract_urls_from_year(year, parse_source=parse_source, form_filter=form_filter)
    celex_and_document_ids_list: list[tuple[str, str]] = []
    for document_id, url in urls_list:
        if "CELEX" in url:
            celex = url.split("CELEX:")[1].split(":")[0]
            celex_and_document_ids_list.append((celex, document_id))
    return celex_and_document_ids_list

