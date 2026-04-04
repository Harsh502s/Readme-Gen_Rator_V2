import logging
from typing import Dict, Any, Optional

from config import Config
from github import Github
from google import genai
from utils import convert_notebook_to_python, extract_text_from_pdf_bytes, simple_extractive_summary, PDF_SUPPORT

logger = logging.getLogger(__name__)

# Reinitialize genai client natively
genai_client = genai.Client(api_key=Config.GEMINI_API_KEY) if Config.GEMINI_API_KEY else None
github_client = Github(Config.GITHUB_TOKEN) if Config.GITHUB_TOKEN else None

def test_model_availability() -> Dict[str, str]:
    working_models = {}
    if not genai_client:
        logger.error("API key not found. Models unavailable.")
        return working_models
        
    try:
        models_list = genai_client.models.list()
        for m in models_list:
            name_lower = m.name.lower()
            
            # Stringent filtering for core text models
            is_valid = (
                "gemini" in name_lower and
                "vision" not in name_lower and
                "audio" not in name_lower and
                "experimental" not in name_lower and
                "preview" not in name_lower and
                "thinking" not in name_lower
            )
            
            if is_valid:
                display = getattr(m, 'display_name', None) or m.name.split('models/')[-1]
                if display not in working_models:
                    working_models[display] = m.name
                    
            if len(working_models) >= 10:
                break
                
        logger.info(f"Dynamically loaded {len(working_models)} top models.")
    except Exception as e:
        logger.error(f"Failed to fetch models dynamically: {e}")
        working_models = {
            "Gemini 2.5 Flash": "gemini-2.5-flash",
            "Gemini 2.5 Pro": "gemini-2.5-pro"
        }
            
    return working_models

def ask_genai_summary(text: str, model_name: str, max_length: int = 1000) -> str:
    """Summarize a large text using the Gemini model"""
    if len(text) <= max_length: return text
    
    if not genai_client:
        return simple_extractive_summary(text)
        
    try:
        prompt = f"Please provide a concise summary of the following text content. Focus on key points and main topics:\n\n{text[:4000]}"
        res = genai_client.models.generate_content(model=model_name, contents=prompt)
        return res.text if res.text else simple_extractive_summary(text)
    except Exception as e:
        logger.warning(f"Summarization failed, using fallback: {e}")
        return simple_extractive_summary(text)

def get_repo_contents(repo_url: str, model_name: Optional[str] = None) -> Dict[str, str]:
    """Fetches repository files based config limits, processing pdf/ipynb appropriately"""
    if not github_client:
        raise ValueError("GitHub access token not configured.")
        
    repo_name = '/'.join(repo_url.rstrip('/').split('/')[-2:])
    repo = github_client.get_repo(repo_name)
    
    all_contents = {}
    total_size = 0
    file_count = 0
    
    for file in repo.get_contents(""):
        if file_count >= Config.MAX_FILES or total_size >= Config.MAX_TOTAL_SIZE:
            logger.info("Reached processing limits.")
            break
            
        if file.type != "file" or file.size > Config.MAX_FILE_SIZE:
            continue
            
        regular_ext = ('.py', '.js', '.jsx', '.ts', '.tsx', '.json', 'package.json', '.txt', '.md',
                       'requirements.txt', '.yaml', '.yml', '.html', '.css', '.go', '.java', '.cpp', '.c')
        
        try:
            if file.path.endswith(regular_ext):
                content = file.decoded_content.decode('utf-8', errors='ignore')
                if total_size + len(content) <= Config.MAX_TOTAL_SIZE:
                    all_contents[file.path] = content
                    total_size += len(content)
                    file_count += 1
                    
            elif file.path.endswith('.ipynb'):
                content = file.decoded_content.decode('utf-8', errors='ignore')
                py_code = convert_notebook_to_python(content)
                if total_size + len(py_code) <= Config.MAX_TOTAL_SIZE:
                    all_contents[f"{file.path}_converted.py"] = py_code
                    total_size += len(py_code)
                    file_count += 1
                    
            elif file.path.endswith('.pdf') and PDF_SUPPORT:
                text = extract_text_from_pdf_bytes(file.decoded_content)
                if text.strip():
                    summary = ask_genai_summary(text, model_name) if model_name else simple_extractive_summary(text)
                    formatted_sum = f"PDF {file.path} Summary:\n{summary}"
                    if total_size + len(formatted_sum) <= Config.MAX_TOTAL_SIZE:
                        all_contents[f"{file.path} (PDF Summary)"] = formatted_sum
                        total_size += len(formatted_sum)
                        file_count += 1
        except Exception as e:
            logger.error(f"Error processing {file.path}: {e}")
            continue
            
    logger.info(f"Fetched {file_count} files for context from {repo_name}")
    return all_contents

def generate_readme_for_repo(repo_url: str, model_name: str, file_contents: Dict[str, str]) -> str:
    """Generate README Markdown using selected GenAI model"""
    if not genai_client:
        raise ValueError("GenAI API Not configured.")
        
    formatted_files = ""
    for fname, content in file_contents.items():
        formatted_files += f"File: {fname}:\n{content}\n\n"
        
    prompt = Config.get_template().format(repo_url=repo_url, file_contents=formatted_files)
    
    try:
        response = genai_client.models.generate_content(
            model=model_name,
            contents=prompt
        )
        return response.text
    except Exception as e:
        logger.error(f"LLM Generation Error: {e}")
        raise e
