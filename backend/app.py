import logging
from flask import Flask, jsonify, request
from flask_cors import CORS
from config import Config
from models import db, UserEntry
from services import test_model_availability, get_repo_contents, generate_readme_for_repo
from utils import PDF_SUPPORT

# Setup logger
logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)

app = Flask(__name__)
CORS(app)

# Database Setup
if Config.DATABASE_URL:
    app.config['SQLALCHEMY_DATABASE_URI'] = Config.DATABASE_URL
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = Config.SQLALCHEMY_TRACK_MODIFICATIONS
    db.init_app(app)
    with app.app_context():
        try:
            db.create_all()
            logger.info("Database initialized successfully.")
        except Exception as e:
            logger.error(f"Failed to initialize database: {e}")
            db = None
else:
    logger.warning("DATABASE_URL not configured. Database logic disabled.")
    db = None

# Initial model availability check
working_models = test_model_availability()

@app.route('/')
def index():
    return jsonify({"message": "Welcome to the README Generator API! Check /healthchecker for status."})

@app.route('/healthchecker')
def healthchecker():
    return jsonify({"status": "Backend is running!"})

@app.route('/models', methods=['GET'])
def get_available_models():
    model_info = {}
    for key, name in working_models.items():
        model_info[key] = {
            "name": name,
            "provider": "Google Gemini",
            "type": "generative"
        }
    return jsonify({
        "available_models": list(working_models.keys()),
        "model_info": model_info,
        "pdf_support": PDF_SUPPORT,
        "notebook_support": True
    })

@app.route('/refresh-models', methods=['POST'])
def refresh_models():
    global working_models
    try:
        working_models = test_model_availability()
        return jsonify({
            "success": True,
            "available_models": list(working_models.keys()),
            "pdf_support": PDF_SUPPORT,
            "notebook_support": True
        })
    except Exception as e:
        logger.error(f"Error refreshing models: {e}")
        return jsonify({"success": False, "error": str(e)}), 500

@app.route('/generate-readme', methods=['POST'])
def generate_readme():
    data = request.json or {}
    repo_url = data.get('repo_url')
    
    available_keys = list(working_models.keys())
    
    # Establish a default model intelligently
    default_model = None
    for pref in ["Gemini 2.5 Flash", "Gemini 2.5 Pro", "Gemini 1.5 Flash"]:
        if pref in available_keys:
            default_model = pref
            break
            
    if not default_model and available_keys:
        default_model = available_keys[0]
        
    model_choice = data.get('model', default_model)
    
    if not repo_url: 
        return jsonify({"error": "Repository URL is required"}), 400
    if not working_models: 
        return jsonify({"error": "No generative models are currently available"}), 500
    if model_choice not in working_models:
        return jsonify({"error": f"Model '{model_choice}' is unavailable."}), 400
        
    try:
        model_name = working_models[model_choice]
        logger.info(f"Generating README for {repo_url} via {model_name}")
        
        repo_contents = get_repo_contents(repo_url, model_name=model_name)
        
        if not repo_contents:
            return jsonify({"error": "Could not fetch or parse any repository contents. Ensure the repo is valid and public."}), 500
            
        readme_markdown = generate_readme_for_repo(repo_url, model_name, repo_contents)
        
        # Save usage to DB if enabled
        if db:
            try:
                entry = UserEntry.query.filter_by(github_link=repo_url).first()
                if entry:
                    entry.model_chosen = model_choice
                else:
                    new_entry = UserEntry(github_link=repo_url, model_chosen=model_choice)
                    db.session.add(new_entry)
                db.session.commit()
            except Exception as e:
                db.session.rollback()
                logger.error(f"Database insertion failed: {e}")
                
        return jsonify({
            "readme": readme_markdown,
            "model_used": model_choice,
            "model_name": model_name,
            "pdf_support": PDF_SUPPORT,
            "notebook_support": True,
            "files_processed": len(repo_contents)
        })
        
    except Exception as e:
        logger.error(f"Failed generating README: {e}", exc_info=True)
        return jsonify({"error": str(e)}), 500

@app.route('/save-entry', methods=['POST'])
def save_entry():
    if not db: 
        return jsonify({"error": "Database disabled"}), 500
        
    data = request.json or {}
    repo_url = data.get('repo_url')
    model_choice = data.get('model_choice')
    
    if not repo_url or not model_choice:
        return jsonify({"error": "Missing params 'repo_url' and 'model_choice'"}), 400
        
    try:
        new_entry = UserEntry(github_link=repo_url, model_chosen=model_choice)
        db.session.add(new_entry)
        db.session.commit()
        return jsonify({"success": True}), 201
    except Exception as e:
        db.session.rollback()
        logger.error(f"Error saving standalone entry: {e}")
        return jsonify({"error": str(e)}), 500

if __name__ == '__main__':
    logger.info("Starting Flask application...")
    app.run(debug=False, host='0.0.0.0', port=5000)
