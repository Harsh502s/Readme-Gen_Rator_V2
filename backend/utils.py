import json
import io
import logging

logger = logging.getLogger(__name__)

try:
    from pypdf import PdfReader
    PDF_SUPPORT = True
except ImportError:
    PDF_SUPPORT = False

def convert_notebook_to_python(notebook_content: str) -> str:
    """Convert Jupyter notebook JSON content to Python code"""
    try:
        notebook_json = json.loads(notebook_content)
        
        kernel_info = ""
        if 'metadata' in notebook_json and 'kernelspec' in notebook_json['metadata']:
            kernel = notebook_json['metadata']['kernelspec']
            kernel_info = f"# Kernel: {kernel.get('display_name', 'Unknown')} ({kernel.get('language', 'python')})\n\n"
        
        python_code = ["# Converted from Jupyter Notebook (.ipynb)", kernel_info]
        cell_count = 0
        
        if 'cells' not in notebook_json:
            return "# Error: No cells found in notebook"
        
        for i, cell in enumerate(notebook_json['cells']):
            cell_type = cell.get('cell_type', 'unknown')
            
            source = cell.get('source', [])
            if isinstance(source, list):
                content = ''.join(source).strip()
            else:
                content = str(source).strip()
                
            if cell_type == 'code':
                cell_count += 1
                python_code.append(f"\n# === Code Cell {cell_count} ===")
                if content:
                    python_code.append(content)
                    
                outputs = cell.get('outputs', [])
                if outputs:
                    python_code.append("\n# Output:")
                    for output in outputs:
                        if 'text' in output:
                            out_text = ''.join(output['text']) if isinstance(output['text'], list) else output['text']
                            for line in str(out_text).split('\n'):
                                if line.strip(): python_code.append(f"# {line}")
                        elif 'data' in output and 'text/plain' in output['data']:
                            out_text = ''.join(output['data']['text/plain']) if isinstance(output['data']['text/plain'], list) else output['data']['text/plain']
                            for line in str(out_text).split('\n'):
                                if line.strip(): python_code.append(f"# {line}")
                                
            elif cell_type in ('markdown', 'raw'):
                python_code.append(f"\n# === {cell_type.capitalize()} Cell {i+1} ===")
                if content:
                    for line in content.split('\n'):
                        python_code.append(f"# {line}")
                        
        python_code.append(f"\n# === Notebook Summary ===")
        python_code.append(f"# Total cells: {len(notebook_json.get('cells', []))}")
        python_code.append(f"# Code cells: {cell_count}")
        
        return '\n'.join(python_code)
    except Exception as e:
        logger.error(f"Notebook conversion failed: {e}")
        return f"# Error converting notebook: {e}"

def extract_text_from_pdf_bytes(pdf_bytes: bytes) -> str:
    """Extract text content from PDF bytes"""
    if not PDF_SUPPORT:
        return "PDF parsing not available - pypdf library not installed"
    
    try:
        pdf_file_like = io.BytesIO(pdf_bytes)
        reader = PdfReader(pdf_file_like)
        full_text = ""
        
        for page_num, page in enumerate(reader.pages):
            page_text = page.extract_text() or ""
            if page_text:
                full_text += f"\n--- Page {page_num + 1} ---\n{page_text}"
                
        return full_text.strip()
    except Exception as e:
        logger.error(f"Error parsing PDF: {e}")
        return f"Error parsing PDF: {str(e)}"

def simple_extractive_summary(text: str, max_sentences: int = 5) -> str:
    """Simple fallback summarization method"""
    if not text.strip():
        return "No content available"
    
    sentences = text.split('. ')
    meaningful_sentences = [s.strip() for s in sentences if len(s.strip()) > 20]
    
    if not meaningful_sentences:
        return text[:500]
        
    return '. '.join(meaningful_sentences[:max_sentences]) + '.'
