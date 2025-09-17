from tavily import TavilyClient
import os
import google.generativeai as genai
import requests
import xml.etree.ElementTree as ET
from urllib.parse import quote_plus


def summarize(result):
    model = genai.GenerativeModel('gemini-1.5-flash-latest')
    with open("token", "r") as file:
        token = file.read()
    genai.configure(api_key=token)
    prompt = f"""
              You are presented with a query and a series of related text.
              Analyze the text and provide a summary of the most relevant information.
              The summary should be short and crisp, yet convey the complete information.
              The query is {result['query']} and the relevant text is
              """ + "\n".join([r['content'] for r in result['results']])
    response = model.generate_content(prompt)
    return response.text

# def get_analysis(query):
#     with open("tavily", "r") as file:
#         token = file.read()
#     client = TavilyClient(token)
#     response = client.search(
#         query=query,
#         include_answer="advanced",
#         search_depth="advanced",
#         max_results=10,
#         chunks_per_source=5
#         )
#     return summarize(response)
def get_search_query(query):
    model = genai.GenerativeModel('gemini-1.5-flash-latest')
    with open("token", "r") as file:
        token = file.read()
    genai.configure(api_key=token)
    prompt = f"""
    You are an expert search query generator. Your task is to extract the 
    essential keywords from a user's question to create a concise and 
    effective search query. Remove all conversational fluff and question words.

    User Question: "Is green tea weight loss real or fake?"
    Search Query: green tea weight loss

    User Question: "Show me research that proves avocados are bad for cholesterol."
    Search Query: avocados bad for cholesterol research

    User Question: "{query}"
    Search Query:
    """
    response = model.generate_content(prompt)
    search_query = response.text.strip()
    print(f"Search query: {search_query}")
    return search_query

def get_papers_ids(query):
    base_url = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/"
    search_query = get_search_query(query)
    search_query = quote_plus(search_query)
    esearch_url = (
        f"{base_url}esearch.fcgi?"
        f"db=pmc"  # Search the PubMed Central database
        f"&term={search_query}"
        f"&retmax=10"  # Get the top 200 results
        f"&rettype=json"
    )
    response = requests.get(esearch_url)
    root = ET.fromstring(response.text)
    id_elements = root.findall('.//IdList/Id')
    id_list = [id_element.text for id_element in id_elements]
    return id_list

def extract_title_from_xml(xml_content: str) -> str:
    """
    Parses the full XML of a PubMed article and extracts the title.

    Args:
        xml_content: A string containing the full XML of the article.

    Returns:
        The article title as a string, or an empty string if not found.
    """
    try:
        # Create an element tree from the XML string
        root = ET.fromstring(xml_content)
        
        # Use .find() with an XPath to locate the article-title tag.
        # The './/' syntax means "search the entire tree for this tag".
        title_element = root.find('.//article-title')
        
        if title_element is not None:
            # .text gets the content between the tags
            return title_element.text.strip()
        else:
            return "Title not found"
            
    except ET.ParseError as e:
        print(f"Error parsing XML: {e}")
        return "XML Parse Error"

def fetch_full_text_from_pmcid(pmcid: str) -> str | None:
    """
    Fetches the full article text in XML format from PubMed Central using its ID.

    Args:
        pmcid: The PubMed Central ID (e.g., "9593498"). 
               Note: Must be the PMCID, not the PMID.

    Returns:
        The full article XML as a string, or None if an error occurs.
    """
    base_url = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/"
    
    # Ensure the ID doesn't have prefixes like "PMC" for the API call
    if pmcid.upper().startswith("PMC"):
        pmcid = pmcid[3:]

    efetch_url = (
        f"{base_url}efetch.fcgi?"
        f"db=pmc"
        f"&id={pmcid}"
        f"&rettype=xml"
        f"&tool=MyStatementValidator"  # Good practice to identify your tool
        f"&email=your.email@example.com" # Good practice to provide contact info
    )
    
    try:
        response = requests.get(efetch_url)
        response.raise_for_status()  # Raises an exception for bad status codes (4xx or 5xx)
        return response.text
    except requests.exceptions.RequestException as e:
        print(f"An error occurred while fetching ID {pmcid}: {e}")
        return None


def get_analysis(query):
    ids = get_papers_ids(query)
    text = [ fetch_full_text_from_pmcid(id) for id in ids ]
    titles = [ extract_title_from_xml(text) for text in text ]
    return titles

