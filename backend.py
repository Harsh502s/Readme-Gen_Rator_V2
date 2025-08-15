import os
import re
from flask import Flask, request, jsonify
from flask_cors import CORS
from dotenv import load_dotenv
from langchain_core.prompts import PromptTemplate
from github import Github
from langchain_ollama import OllamaLLM
import google.generativeai as genai
import ast

# Load environment variables from .env file
load_dotenv()

app = Flask(__name__)
CORS(app)

# Configuration constants

MAX_FILES = int(os.getenv("MAX_FILES", 20))  # Default to 20 files
MAX_FILE_SIZE = int(os.getenv("MAX_FILE_SIZE", 10485760))  # Default to 10 MB
MAX_TOTAL_SIZE = int(os.getenv("MAX_TOTAL_SIZE", 52428800))  # Default to 50 MB

# Recommended Gemini models
RECOMMENDED_GEMINI_MODELS = ast.literal_eval(os.getenv("GEMINI_MODELS", "{}"))

# Initialize GitHub
github_token = os.getenv("GITHUB_ACCESS_TOKEN")
if not github_token:
    print("Error: GITHUB_ACCESS_TOKEN not found in .env file.")
    exit(1)
else:
    print("✓ GitHub API configured")
g = Github(github_token)

# Initialize Google Gemini
gemini_api_key = os.getenv("GOOGLE_GEMINI_API_KEY")
if gemini_api_key:
    genai.configure(api_key=gemini_api_key)
    print("✓ Google Gemini API configured")
else:
    print("⚠ Google Gemini API key not found. Gemini models will not be available.")

def test_model_availability():
    """Test which models are available and working"""
    available_models = {}
    
    # Get Gemini models from predefined list
    gemini_models = RECOMMENDED_GEMINI_MODELS if gemini_api_key else {}
    
    
    print(f"Testing {len(gemini_models)} models for availability...")
    
    for model_key, model_name in gemini_models.items():
        try:
            # Test Gemini models
            if gemini_api_key:
                try:
                    test_model = genai.GenerativeModel(model_name)
                    # Test with a simple prompt
                    test_response = test_model.generate_content("Hello")
                    if test_response and test_response.text:
                        available_models[model_key] = model_name
                        print(f"✓ Gemini model '{model_key}' is available and working")
                    else:
                        print(f"✗ Gemini model '{model_key}' returned empty response")
                except Exception as e:
                    print(f"✗ Gemini model '{model_key}' failed test: {e}")
            else:
                print(f"✗ Gemini model '{model_key}' skipped: API key not configured")
        except Exception as e:
            print(f"✗ Model '{model_key}' is not available: {e}")
    
    if not available_models:
        print("Error: No models are available. Please make sure Ollama is running and models are installed, or configure Gemini API key.")
        exit(1)
    
    return available_models, gemini_models

# Test models at startup
working_models, gemini_model_list = test_model_availability()
print(f"Working models: {list(working_models.keys())}")

def get_llm_instance(model_choice):
    """Get LLM instance based on user's model choice"""
    if model_choice not in working_models:
        raise ValueError(f"Model '{model_choice}' is not available or not working. Available models: {list(working_models.keys())}")
    
    model_name = working_models[model_choice]
    
    try:
        # Return Gemini model instance
        gemini_model = genai.GenerativeModel(model_name)
        print(f"Successfully initialized {model_name} (Gemini) model")
        return {"type": "gemini", "model": gemini_model, "name": model_name}
    except Exception as e:
        raise Exception(f"Error initializing {model_name}: {e}")

def generate_content_with_model(llm_instance, prompt_text):
    """Generate content using either Gemini or Ollama model"""
    try:
        response = llm_instance["model"].generate_content(prompt_text)
        return response.text
    except Exception as e:
        raise Exception(f"Error generating content with {llm_instance['name']}: {e}")

def get_repo_contents(repo_url):
    """Fetches the contents of a GitHub repository with size and count limits."""
    try:
        print(f"Fetching repository: {repo_url}")
        repo_name = repo_url.split('/')[-2] + '/' + repo_url.split('/')[-1]
        repo = g.get_repo(repo_name)
        
        contents = {}
        file_count = 0
        total_content_size = 0
        
        print(f"Starting to process repository files...")
        
        for file in repo.get_contents(""):
            # Check limits
            if file_count >= MAX_FILES:
                print(f"Reached maximum file limit ({MAX_FILES})")
                break
                
            if total_content_size >= MAX_TOTAL_SIZE:
                print(f"Reached maximum total size limit ({MAX_TOTAL_SIZE} bytes)")
                break
            
            if file.type == "file" and file.size <= MAX_FILE_SIZE:
                if file.path.endswith(('.py', '.js', '.jsx', '.ts', '.tsx', '.json',
                                        'package.json', 'requirements.txt', '.yaml', '.yml',
                                        '.md', '.txt', '.html', '.css', '.go', '.java', 
                                        '.cpp', '.c', '.h', '.php', '.rb', '.swift', '.kt')):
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
            else:
                if file.type == "file":
                    print(f"Skipping {file.path} - file too large ({file.size} bytes)")
        
        print(f"Fetched {len(contents)} files from repository (total size: {total_content_size} bytes)")
        return contents
        
    except Exception as e:
        print(f"Error fetching repo contents: {e}")
        return None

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
    gemini_models_info = []
    
    for model_key in working_models.keys():
        if model_key in gemini_model_list:
            model_info[model_key] = {
                "name": working_models[model_key],
                "provider": "Google Gemini",
                "type": "gemini"
            }
            gemini_models_info.append({
                "key": model_key,
                "name": working_models[model_key],
                "provider": "Google Gemini"
            })
        else:
            pass
    
    return jsonify({
        "available_models": list(working_models.keys()),
        "model_info": model_info
    })

@app.route('/refresh-models', methods=['POST'])
def refresh_models():
    """Endpoint to refresh and re-test model availability"""
    global working_models, gemini_model_list
    
    print("Refreshing model availability...")
    try:
        working_models, gemini_model_list = test_model_availability()
        
        return jsonify({
            "success": True,
            "message": "Models refreshed successfully",
            "available_models": list(working_models.keys())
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
    
    # Default to best recommended Gemini model, fallback to first available model
    default_model = None
    gemini_models = [k for k in working_models.keys() if k in gemini_model_list]
    
    # Prioritize recommended models in order of preference
    recommended_order = [ "gemini-2.5-pro","gemini-2.0-flash","gemini-2.0-flash-thinking-exp",
                        "gemini-2.0-flash-exp","gemini-1.5-flash-latest"]
    
    for recommended in recommended_order:
        if recommended in gemini_models:
            default_model = recommended
            break
    
    # If no recommended Gemini model is available, use first available Gemini model
    if not default_model and gemini_models:
        default_model = gemini_models[0]
    
    # If no Gemini models, use first available model
    if not default_model:
        default_model = list(working_models.keys())[0] if working_models else None
    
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
    
    try:
        repo_contents = get_repo_contents(repo_url)
    except Exception as e:
        return jsonify({"error": f"Error fetching repository: {str(e)}"}), 500
    
    if not repo_contents:
        return jsonify({"error": "Could not fetch repository contents"}), 500

    print(f"Retrieved {len(repo_contents)} files")

    # Get the appropriate LLM instance
    try:
        llm_instance = get_llm_instance(model_choice)
    except Exception as e:
        return jsonify({"error": f"Error initializing model: {str(e)}"}), 500

    # Create the prompt template
    template = """
        You are an expert technical writer with extensive experience in creating clear, engaging, and comprehensive documentation for software projects.

        Your task is to generate a high-quality, professional GitHub README.md file in HTML format based on the provided project context, code snippets, and file descriptions.

        The README should be well-organized, visually appealing, and detailed enough to give users a complete understanding of the project, its purpose, and how to use it effectively.

        ---

        ### IMPORTANT FORMATTING REQUIREMENTS:

        **OUTPUT FORMAT:** Generate ONLY the HTML body content using proper HTML tags. DO NOT include <html>, <head>, or <body> tags - only the content that would go inside the body.

        **HTML STRUCTURE REQUIREMENTS:**
        - Use semantic HTML tags for better accessibility and structure
        - Include proper heading hierarchy (h1, h2, h3)
        - Use appropriate tags for lists (ul, ol, li)
        - Include code blocks with <pre><code> tags
        - Use tables for structured data
        - Include proper paragraph tags and line breaks
        - Add emphasis with <strong> and <em> tags where appropriate
        - **CRITICAL: Do NOT include any line breaks (\n) or newline characters in your response**
        - **Generate the entire HTML content as a single continuous line**
        - **Use proper HTML spacing and indentation through HTML structure, not line breaks**

        ---

        ### CONTENT STRUCTURE AND GUIDELINES:

        **1. PROJECT TITLE:**
        - Create an engaging, descriptive title using <h1> tag
        - Make it catchy and representative of the project's purpose
        - Consider adding a subtitle or tagline if appropriate

        **2. INTRODUCTION:**
        - Use <h2> for section heading
        - Provide a compelling overview in <p> tags
        - Explain the project's purpose, main problem it solves, and value proposition
        - Include why this project exists and who it's for
        - Make it engaging and informative

        **3. FEATURES:**
        - Use <h2> for section heading
        - Create an unordered list <ul> with <li> items
        - Highlight key functionalities and unique selling points
        - Focus on what makes this project stand out
        - Use <strong> tags for emphasis on important features

        **4. INSTALLATION:**
        - Use <h2> for section heading
        - Provide step-by-step instructions using ordered list <ol>
        - Include prerequisites as a separate subsection <h3>
        - Use <pre><code> blocks for command-line instructions
        - Cover repository cloning, dependency installation, and configuration
        - Include system requirements if applicable

        **5. USAGE:**
        - Use <h2> for section heading
        - Provide practical examples using <pre><code> blocks
        - Include multiple usage scenarios if applicable
        - Show input/output examples where relevant
        - Use <h3> for subsections if there are multiple usage patterns

        **6. API ENDPOINTS (if applicable):**
        - Use <h2> for section heading
        - Create a comprehensive table using <table>, <thead>, <tbody>, <tr>, <th>, <td>
        - Include columns for: Method, Endpoint, Description, Parameters (if any), Response
        - Use <code> tags for endpoint paths and HTTP methods
        - Add example requests/responses in <pre><code> blocks

        **7. TECHNOLOGIES USED:**
        - Use <h2> for section heading
        - Create an unordered list <ul> with <li> items
        - Group by categories if there are many technologies (e.g., Frontend, Backend, Database)
        - Include version numbers where relevant
        - Use <strong> tags for main technologies

        **8. PROJECT STRUCTURE (if complex):**
        - Use <h2> for section heading
        - Show directory structure using <pre><code> blocks
        - Explain key files and folders
        - Help users understand the codebase organization

        **9. CONFIGURATION:**
        - Use <h2> for section heading (if environment variables or config files are needed)
        - Provide example configuration files
        - Explain required environment variables
        - Use <pre><code> blocks for configuration examples

        **10. CONTRIBUTING:**
        - Use <h2> for section heading
        - Provide clear guidelines using ordered list <ol> or paragraph <p> tags
        - Include instructions for forking, branching, and pull requests
        - Mention coding standards if any
        - Add contact information or links to contribution guidelines

        **11. LICENSE:**
        - Use <h2> for section heading
        - Mention the license type
        - Include a link to the full license file if available
        - Use <p> tags for license description

        **12. ADDITIONAL SECTIONS (if applicable):**
        - **Screenshots/Demo:** If it's a visual project, mention where screenshots would go
        - **Testing:** How to run tests using <pre><code> blocks
        - **Deployment:** Deployment instructions if applicable
        - **Troubleshooting:** Common issues and solutions
        - **Acknowledgments:** Credits and thanks

        ---

        ### STYLE AND TONE GUIDELINES:

        - Use professional yet approachable language
        - Be concise but comprehensive
        - Include practical, actionable information
        - Use clear, descriptive headings
        - Ensure logical flow between sections
        - Make it scannable with proper HTML structure

        ### HTML BEST PRACTICES:

        - Use semantic HTML5 tags
        - Include proper attributes (class, id) where beneficial
        - Ensure proper nesting of elements
        - Use tables responsibly for tabular data
        - Include alt attributes for any image references
        - Maintain consistent indentation and formatting

        ---

        ### CONTEXTUAL INFORMATION:

        **Repository URL:** {repo_url}

        **Project Files and Content:**
        {file_contents}

        ---

        **TASK:** Based on the above repository information and guidelines, generate a comprehensive, professional README file containing ONLY the HTML body content (no <html>, <head>, or <body> tags). Analyze the code files to understand the project's purpose, technology stack, and functionality, then create documentation that would help both developers and users understand and use this project effectively.

        **OUTPUT:** Provide ONLY the HTML body content as a single continuous line without any line breaks (\n) or newline characters. The content should be properly structured with HTML tags but formatted as one unbroken string that can be directly inserted into an HTML body element.
        """
    # Format the file contents for the prompt
    formatted_files = ""
    total_prompt_size = 0
    
    for filename, content in repo_contents.items():
        file_section = f"### File: {filename}\n\n```\n{content}\n```\n\n"
        if total_prompt_size + len(file_section) <= MAX_TOTAL_SIZE:
            formatted_files += file_section
            total_prompt_size += len(file_section)
        else:
            print(f"Skipping {filename} in prompt - would exceed size limit")
            break

    print(f"Total prompt size: {total_prompt_size} characters")
    print(f"Sending request to {model_choice} model...")

    # Format the final prompt
    final_prompt = template.format(repo_url=repo_url, file_contents=formatted_files)

    try:
        readme = generate_content_with_model(llm_instance, final_prompt)
        readme = re.sub(r'\n+', ' ', readme)  # Remove any newlines in the response
        print("Successfully generated README")
        return jsonify({
            "readme": readme,
            "model_used": model_choice,
            "model_name": working_models[model_choice],
            "provider": "Google Gemini" if model_choice in gemini_model_list else "Ollama",
            "is_recommended": model_choice in RECOMMENDED_GEMINI_MODELS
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
    app.run(debug=False, port=5000, host='0.0.0.0')