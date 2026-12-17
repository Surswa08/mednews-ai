from fastmcp import FastMCP
from mednews.adapters.pubmed import fetch_pubmed
from mednews.adapters.europe_pmc import fetch_europe_pmc
from mednews.adapters.openfda import fetch_openfda_recalls
from mednews.adapters.clinicaltrials import fetch_clinical_trials

mcp = FastMCP("MedNews Source Tools")

@mcp.tool()
def search_pubmed(query: str, limit: int = 10) -> list[dict]:
    """Search PubMed records. Returns metadata and abstracts where supplied by NCBI."""
    return fetch_pubmed(query=query, limit=min(max(limit, 1), 50))

@mcp.tool()
def search_europe_pmc(query: str, limit: int = 10) -> list[dict]:
    """Search Europe PMC records; check article-level licence before reuse."""
    return fetch_europe_pmc(query=query, limit=min(max(limit, 1), 50))

@mcp.tool()
def get_openfda_recalls(limit: int = 20) -> list[dict]:
    """Retrieve ongoing drug enforcement/recall records from openFDA."""
    return fetch_openfda_recalls(limit=min(max(limit, 1), 50))

@mcp.tool()
def search_clinical_trials(query: str, limit: int = 10) -> list[dict]:
    """Search ClinicalTrials.gov study records."""
    return fetch_clinical_trials(query=query, limit=min(max(limit, 1), 50))

if __name__ == "__main__":
    mcp.run()
