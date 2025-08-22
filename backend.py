import os
import re
import io
from flask import Flask, request, jsonify
from flask_cors import CORS
from dotenv import load_dotenv
from langchain_core.prompts import PromptTemplate
from github import Github
import google.generativeai as genai
import ast



# Open and read the template file
with open('template.txt', 'r') as file:
    template_content = file.read()

# Add these new imports for PDF processing
try:
    from PyPDF2 import PdfReader
    PDF_SUPPORT = True
    print("✓ PDF parsing support enabled")
except ImportError:
    PDF_SUPPORT = False
    print("⚠ pypdf not installed. PDF parsing disabled. Install with: pip install pypdf")

# Load environment variables from .env file
load_dotenv()

app = Flask(__name__)
CORS(app)

# Configuration constants
MAX_FILES = int(os.getenv("MAX_FILES", 20))  # Default to 20 files
MAX_FILE_SIZE = int(os.getenv("MAX_FILE_SIZE", 50485760))  # Default to 10 MB
MAX_TOTAL_SIZE = int(os.getenv("MAX_TOTAL_SIZE", 92428800))  # Default to 50 MB

# Available models configuration
AVAILABLE_MODELS = ast.literal_eval(os.getenv("AVAILABLE_MODELS", "{}"))

# Initialize GitHub
github_token = os.getenv("GITHUB_ACCESS_TOKEN")
if not github_token:
    print("Error: GITHUB_ACCESS_TOKEN not found in .env file.")
    exit(1)
else:
    print("✓ GitHub API configured")
g = Github(github_token)

# Initialize API
api_key = os.getenv("GOOGLE_GEMINI_API_KEY")
if api_key:
    genai.configure(api_key=api_key)
    print("✓ API configured")
else:
    print("⚠ API key not found. Models will not be available.")

def extract_text_from_pdf_bytes(pdf_bytes):
    """Extract text content from PDF bytes"""
    if not PDF_SUPPORT:
        return "PDF parsing not available - pypdf library not installed"
    
    try:
        pdf_file_like = io.BytesIO(pdf_bytes)
        reader = PdfReader(pdf_file_like)
        full_text = ""
        
        for page_num, page in enumerate(reader.pages):
            try:
                page_text = page.extract_text() or ""
                full_text += f"\n--- Page {page_num + 1} ---\n{page_text}"
            except Exception as e:
                print(f"Error extracting text from page {page_num + 1}: {e}")
                continue
        
        return full_text.strip()
    except Exception as e:
        print(f"Error parsing PDF: {e}")
        return f"Error parsing PDF: {str(e)}"

def summarize_text_with_model(text, model_instance, max_length=1000):
    """Summarize text using the configured AI model"""
    if not text.strip():
        return "No content to summarize"
    
    # If text is already short enough, return as is
    if len(text) <= max_length:
        return text
    
    try:
        summarize_prompt = f"""
        Please provide a concise summary of the following text content. Focus on the key points, main topics, and important information. Keep the summary informative but brief:

        {text[:4000]}  # Limit input to avoid token limits

        Summary:
        """
        
        summary = generate_content_with_model(model_instance, summarize_prompt)
        return summary or text[:max_length]  # Fallback to truncated text
    except Exception as e:
        print(f"Error summarizing text: {e}")
        # Fallback: simple extractive summary (first few sentences)
        sentences = text.split('. ')
        summary_sentences = sentences[:5]  # Take first 5 sentences
        return '. '.join(summary_sentences)[:max_length]

def simple_extractive_summary(text, max_sentences=5):
    """Simple fallback summarization method"""
    if not text.strip():
        return "No content available"
    
    sentences = text.split('. ')
    # Remove very short sentences and clean up
    meaningful_sentences = [s.strip() for s in sentences if len(s.strip()) > 20]
    
    if not meaningful_sentences:
        return text[:500]  # Fallback to first 500 chars
    
    # Take first few meaningful sentences
    summary_sentences = meaningful_sentences[:max_sentences]
    return '. '.join(summary_sentences) + '.'

def test_model_availability():
    """Test which models are available and working"""
    available_models = {}
    
    # Get models from configuration
    models = AVAILABLE_MODELS if api_key else {}
    
    print(f"Testing {len(models)} models for availability...")
    
    for model_key, model_name in models.items():
        try:
            if api_key:
                try:
                    test_model = genai.GenerativeModel(model_name)
                    # Test with a simple prompt
                    test_response = test_model.generate_content("Hello")
                    if test_response and test_response.text:
                        available_models[model_key] = model_name
                        print(f"✓ Model '{model_key}' is available and working")
                    else:
                        print(f"✗ Model '{model_key}' returned empty response")
                except Exception as e:
                    print(f"✗ Model '{model_key}' failed test: {e}")
            else:
                print(f"✗ Model '{model_key}' skipped: API key not configured")
        except Exception as e:
            print(f"✗ Model '{model_key}' is not available: {e}")
    
    if not available_models:
        print("Error: No models are available. Please configure API key.")
        exit(1)
    
    return available_models

# Test models at startup
working_models = test_model_availability()
print(f"Working models: {list(working_models.keys())}")

def get_model_instance(model_choice):
    """Get model instance based on user's model choice"""
    if model_choice not in working_models:
        raise ValueError(f"Model '{model_choice}' is not available or not working. Available models: {list(working_models.keys())}")
    
    model_name = working_models[model_choice]
    
    try:
        model = genai.GenerativeModel(model_name)
        print(f"Successfully initialized {model_name} model")
        return {"model": model, "name": model_name}
    except Exception as e:
        raise Exception(f"Error initializing {model_name}: {e}")

def generate_content_with_model(model_instance, prompt_text):
    """Generate content using model"""
    try:
        response = model_instance["model"].generate_content(prompt_text)
        return response.text
    except Exception as e:
        raise Exception(f"Error generating content with {model_instance['name']}: {e}")

def get_repo_contents(repo_url):
    """Fetches the contents of a GitHub repository with size and count limits, including PDF processing."""
    try:
        print(f"Fetching repository: {repo_url}")
        repo_name = repo_url.split('/')[-2] + '/' + repo_url.split('/')[-1]
        repo = g.get_repo(repo_name)
        
        contents = {}
        pdf_contents = {}  # Separate storage for PDF content
        file_count = 0
        total_content_size = 0
        
        print(f"Starting to process repository files...")
        
        # Get a model instance for PDF summarization
        model_instance = None
        if working_models:
            try:
                default_model = list(working_models.keys())[0]
                model_instance = get_model_instance(default_model)
            except Exception as e:
                print(f"Could not initialize model for PDF summarization: {e}")
        
        for file in repo.get_contents(""):
            # Check limits
            if file_count >= MAX_FILES:
                print(f"Reached maximum file limit ({MAX_FILES})")
                break
                
            if total_content_size >= MAX_TOTAL_SIZE:
                print(f"Reached maximum total size limit ({MAX_TOTAL_SIZE} bytes)")
                break
            
            if file.type == "file" and file.size <= MAX_FILE_SIZE:
                # Regular file extensions (existing logic)
                regular_extensions = ('.py', '.js', '.jsx', '.ts', '.tsx', '.json',
                                    'package.json', 'requirements.txt', '.yaml', '.yml',
                                    '.md', '.txt', '.html', '.css', '.go', '.java', 
                                    '.cpp', '.c', '.h', '.php', '.rb', '.swift', '.kt')
                
                if file.path.endswith(regular_extensions):
                    try:
                        print(f"Processing file: {file.path} (size: {file.size} bytes)")
                        file_content = file.decoded_content.decode('utf-8')
                        
                        # Check if adding this file would exceed total size limit
                        if total_content_size + len(file_content) <= MAX_TOTAL_SIZE:
                            contents[file.path] = file_content
                            total_content_size += len(file_content)
                            file_count += 1
                            print(f"Successfully processed {file.path}")
                        else:
                            print(f"Skipping {file.path} - would exceed total size limit")
                            break
                            
                    except Exception as e:
                        print(f"Could not decode file {file.path}: {e}")
                        continue
                
                # PDF file processing (new logic)
                elif file.path.endswith('.pdf'):
                    if not PDF_SUPPORT:
                        print(f"Skipping PDF {file.path} - PDF support not available")
                        continue
                    
                    try:
                        print(f"Processing PDF file: {file.path} (size: {file.size} bytes)")
                        pdf_bytes = file.decoded_content
                        
                        # Extract text from PDF
                        pdf_text = extract_text_from_pdf_bytes(pdf_bytes)
                        
                        if pdf_text and pdf_text.strip():
                            # Summarize the PDF content
                            if model_instance:
                                try:
                                    summarized_content = summarize_text_with_model(pdf_text, model_instance)
                                    print(f"Successfully summarized PDF {file.path}")
                                except Exception as e:
                                    print(f"AI summarization failed for {file.path}, using fallback: {e}")
                                    summarized_content = simple_extractive_summary(pdf_text)
                            else:
                                summarized_content = simple_extractive_summary(pdf_text)
                            
                            # Format the PDF content for inclusion
                            formatted_pdf_content = f"""
PDF Document: {file.path}
Size: {file.size} bytes
Content Summary:
{summarized_content}

---
                            """.strip()
                            
                            # Check size limits
                            if total_content_size + len(formatted_pdf_content) <= MAX_TOTAL_SIZE:
                                pdf_contents[f"{file.path} (PDF Summary)"] = formatted_pdf_content
                                total_content_size += len(formatted_pdf_content)
                                file_count += 1
                                print(f"Successfully processed and summarized PDF {file.path}")
                            else:
                                print(f"Skipping PDF {file.path} - summary would exceed total size limit")
                        else:
                            print(f"No readable text found in PDF {file.path}")
                            
                    except Exception as e:
                        print(f"Error processing PDF {file.path}: {e}")
                        continue
                        
            else:
                if file.type == "file":
                    print(f"Skipping {file.path} - file too large ({file.size} bytes) or unsupported type")
        
        # Merge regular contents and PDF contents
        all_contents = {**contents, **pdf_contents}
        
        print(f"Fetched {len(contents)} regular files and {len(pdf_contents)} PDF files from repository")
        print(f"Total files processed: {len(all_contents)} (total size: {total_content_size} bytes)")
        return all_contents
        
    except Exception as e:
        print(f"Error fetching repo contents: {e}")
        return None

# Rest of your existing routes remain the same...
@app.route('/')
def index():
    return "Welcome to the README Generator API! Use /healthchecker to check if the backend is running."

@app.route('/healthchecker')
def home():
    return "Backend is running!"

@app.route('/models', methods=['GET'])
def get_available_models():
    """Endpoint to get available models with detailed information"""
    model_info = {}
    
    for model_key in working_models.keys():
        model_info[model_key] = {
            "name": working_models[model_key],
            "provider": "AI Model",
            "type": "generative"
        }
    
    return jsonify({
        "available_models": list(working_models.keys()),
        "model_info": model_info,
        "pdf_support": PDF_SUPPORT
    })

@app.route('/refresh-models', methods=['POST'])
def refresh_models():
    """Endpoint to refresh and re-test model availability"""
    global working_models
    
    print("Refreshing model availability...")
    try:
        working_models = test_model_availability()
        
        return jsonify({
            "success": True,
            "message": "Models refreshed successfully",
            "available_models": list(working_models.keys()),
            "pdf_support": PDF_SUPPORT
        })
    except Exception as e:
        return jsonify({
            "success": False,
            "error": f"Error refreshing models: {str(e)}"
        }), 500

@app.route('/generate-readme', methods=['POST'])
def generate_readme():
    print("Starting README generation...")
    
    data = request.json
    repo_url = data.get('repo_url')
    
    # Default to first available model or preferred order
    default_model = None
    available_model_keys = list(working_models.keys())
    
    # Prioritize models in order of preference if configured
    preferred_order = ["model-pro", "model-flash", "model-standard"]
    
    for preferred in preferred_order:
        if preferred in available_model_keys:
            default_model = preferred
            break
    
    # If no preferred model is available, use first available model
    if not default_model and available_model_keys:
        default_model = available_model_keys[0]
    
    model_choice = data.get('model', default_model)

    if not repo_url:
        return jsonify({"error": "Repository URL is required"}), 400
    
    if not model_choice:
        return jsonify({"error": "No models available"}), 500
    
    # Validate model choice
    if model_choice not in working_models:
        return jsonify({
            "error": f"Model '{model_choice}' is not available or not working. Available models: {list(working_models.keys())}"
        }), 400
    
    print(f"Processing repository: {repo_url}")
    print(f"Using model: {model_choice} ({working_models[model_choice]})")
    print(f"PDF support: {'enabled' if PDF_SUPPORT else 'disabled'}")
    
    try:
        repo_contents = get_repo_contents(repo_url)
    except Exception as e:
        return jsonify({"error": f"Error fetching repository: {str(e)}"}), 500
    
    if not repo_contents:
        return jsonify({"error": "Could not fetch repository contents"}), 500

    print(f"Retrieved {len(repo_contents)} files")

    # Get the appropriate model instance
    try:
        model_instance = get_model_instance(model_choice)
    except Exception as e:
        return jsonify({"error": f"Error initializing model: {str(e)}"}), 500

    # Your existing template remains the same...
    template = template_content
    if not template:
        return jsonify({"error": "Template file is empty or not found"}), 500
    print("Template loaded successfully", str(len(template)))
    # Format the file contents for the prompt (rest of the function remains the same)
    formatted_files = ""
    total_prompt_size = 0
    
    for filename, content in repo_contents.items():
        formatted_files += f""" File: {filename} : {content}\n\n""" 
        total_prompt_size += len(formatted_files)

    print(f"Total prompt size: {total_prompt_size} characters")
    print(f"Sending request to {model_choice} model...")

    # Format the final prompt
    final_prompt = template.format(repo_url=repo_url, file_contents=formatted_files)
    
    print(f"Final prompt size: {len(final_prompt)} characters")

    try:
        readme = generate_content_with_model(model_instance, final_prompt)
        readme = re.sub(r'\n+', ' ', readme)  # Remove any newlines in the response
        print("Successfully generated README")
        return jsonify({
            "readme": readme,
            "model_used": model_choice,
            "model_name": working_models[model_choice],
            "pdf_support": PDF_SUPPORT,
            "pdf_files_processed": len([k for k in repo_contents.keys() if 'PDF Summary' in k])
        })
        
    except Exception as e:
        print(f"Error during README generation: {str(e)}")
        return jsonify({"error": f"Error generating README: {str(e)}"}), 500

if __name__ == '__main__':
    print("Starting Flask application...")
    print(f"Configuration:")
    print(f"- Max files: {MAX_FILES}")
    print(f"- Max file size: {MAX_FILE_SIZE} bytes")
    print(f"- Max total size: {MAX_TOTAL_SIZE} bytes")
    print(f"- Working models: {list(working_models.keys())}")
    print(f"- PDF support: {'enabled' if PDF_SUPPORT else 'disabled'}")
    app.run(debug=True, port=5000, host='0.0.0.0')
