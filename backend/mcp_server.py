"""MCP server (stdio): generate a README for a public repo, or verify one against the repo's code.

Run with `python mcp_server.py` from backend/. It uses GROQ_API_KEY / GEMINI_API_KEY from the environment.
"""
import agent
import ingest
import services
import verify
from llm import LLM, LLMError
from mcp.server.mcpserver import MCPServer

server = MCPServer("readme-generator")


def _files(repo_url: str):
    try:
        return ingest.fetch_repo(services.parse_repo_url(repo_url))
    except (ValueError, ingest.RepoError) as error:
        raise ValueError(str(error)) from error


def generate(repo_url: str, llm: LLM | None = None) -> dict:
    """Run the agent on a public repo and return the README and its verification counts."""
    files = _files(repo_url)
    try:
        result = agent.run(files, repo_url, llm or LLM())
    except LLMError as error:
        raise ValueError(f"The language model could not answer: {error}") from error
    return {"readme": result.readme, "claims_checked": result.claims,
            "claims_fixed": result.issues_first_pass - result.issues_final, "claims_removed": result.issues_final}


def verify_markdown(repo_url: str, markdown: str) -> dict:
    """Check the files, commands, env vars, routes and clone URLs a README names against the repo."""
    issues, claims = verify.check(markdown, verify.Facts(_files(repo_url), repo_url))
    return {"claims_checked": claims,
            "unsupported": [{"kind": i.kind, "claim": i.claim, "line": i.line} for i in issues]}


@server.tool()
def generate_readme(repo_url: str) -> dict:
    """Write a README for a public GitHub repo (https://github.com/owner/name), checked against its code."""
    return generate(repo_url)


@server.tool()
def verify_readme(repo_url: str, markdown: str) -> dict:
    """List the claims in a README (files, commands, env vars, routes) that the repo's code does not support."""
    return verify_markdown(repo_url, markdown)


if __name__ == "__main__":
    server.run()
