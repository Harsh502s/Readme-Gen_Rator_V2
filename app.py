import streamlit as st
import requests
import os
import time
from ast import literal_eval
from dotenv import load_dotenv
load_dotenv()

# Configuration
BASE_URL = str(os.getenv("API_BASE_URL", "http://127.0.0.1:5000"))

# Set page config
st.set_page_config(
    page_title="README Generator",
    page_icon="📝",
    layout="wide",
    initial_sidebar_state="expanded"
)

def check_backend_health():
    """Check if backend is running"""
    try:
        response = requests.get(f"{BASE_URL}/healthchecker", timeout=5)
        return response.status_code == 200
    except:
        return False

def get_available_models():
    """Fetch available models from backend"""
    try:
        response = requests.get(f"{BASE_URL}/models", timeout=10)
        if response.status_code == 200:
            return response.json()
        return None
    except Exception as e:
        st.error(f"Error fetching models: {str(e)}")
        return None

def generate_readme(repo_url, model=None):
    """Generate README using the backend API"""
    try:
        payload = {"repo_url": repo_url}
        if model:
            payload["model"] = model
            
        response = requests.post(
            f"{BASE_URL}/generate-readme",
            json=payload,
            timeout=120  # 2 minutes timeout
        )
        
        if response.status_code == 200:
            return response.json()
        else:
            error_data = response.json() if response.content else {"error": "Unknown error"}
            return {"error": error_data.get("error", "Request failed")}
            
    except requests.exceptions.Timeout:
        return {"error": "Request timed out. The generation is taking longer than expected."}
    except Exception as e:
        return {"error": f"Connection error: {str(e)}"}

def main():
    # Initialize session state for results
    if 'readme_result' not in st.session_state:
        st.session_state.readme_result = None
    if 'show_results' not in st.session_state:
        st.session_state.show_results = False

    # Header with containers for better layout
    header_container = st.container()
    with header_container:
        col1, col2, col3 = st.columns([1, 3, 1])
        with col2:
            st.title("📝 README Generator", anchor=False)
            st.markdown("##### Generate professional README files from GitHub repositories using Google Gemini AI")
    
    st.divider()
    
    # Check backend health
    if not check_backend_health():
        st.error("🚨 **Backend server is not running!**", icon="❌")
        st.info("Please start the Flask backend")
        st.stop()
    
    # Sidebar for configuration
    with st.sidebar:
        st.header("⚙️ Configuration", divider="blue")
        
        # Get available models
        models_data = get_available_models()
        
        if models_data:
            st.success("Connected to backend", icon="✅")
            
            available_models = models_data.get('available_models', [])
            model_info = models_data.get('model_info', {})
            
            if available_models:
                
                # Model selection
                model_options = ["Auto (Best Recommended)"] + available_models
                selected_model = st.selectbox(
                    "Choose Gemini Model:",
                    model_options,
                    help="Select 'Auto' to use the best recommended Gemini model automatically",
                    index=0
                )
                
                # Show detailed model info
                if selected_model != "Auto (Best Recommended)":
                    if selected_model in model_info:
                        info = model_info[selected_model]
                        with st.container(border=True):
                            st.write("**Selected Model Info:**")
                            st.write(f"• **Model:** {info.get('name', 'Unknown')}")
                            st.write(f"• **Provider:** {info.get('provider', 'Unknown')}")
                            st.write(f"• **Type:** {info.get('type', 'Unknown').title()}")
                else:
                    st.info("🎯 Auto mode selects the best available Gemini model", icon="ℹ️")
                
                # Show all available models in expander
                with st.expander("📋 View All Available Models"):
                    for i, model_key in enumerate(available_models, 1):
                        if model_key in model_info:
                            info = model_info[model_key]
                            st.write(f"{i}. **{model_key}**")
                        else:
                            st.write(f"{i}. {model_key}")
                
            else:
                st.error("No Gemini models available", icon="❌")
                with st.container(border=True):
                    st.write("**Please ensure:**")
                    st.write("• Google Gemini API key is configured")
                    st.write("• Models are properly configured in the backend")
                selected_model = None
            
            # Model refresh button
            if st.button("🔄 Refresh Models", type="secondary", use_container_width=True):
                with st.spinner("Refreshing models..."):
                    try:
                        refresh_response = requests.post(f"{BASE_URL}/refresh-models", timeout=30)
                        if refresh_response.status_code == 200:
                            st.success("Models refreshed successfully!")
                            st.rerun()
                        else:
                            st.error("Failed to refresh models")
                    except Exception as e:
                        st.error(f"Error refreshing models: {str(e)}")
        else:
            st.error("Cannot connect to backend", icon="❌")
            selected_model = None
    
    # Main content area
    main_col1, main_col2 = st.columns([1.5, 0.75], gap="medium")
    
    with main_col1:
        # Generation container
        generation_container = st.container()
        
        with generation_container:
            st.header("🔗 Repository Input & Generation", divider="green")
            
            # GitHub URL input
            repo_url = st.text_input(
                "GitHub Repository URL:",
                placeholder="https://github.com/username/repository-name",
                help="Enter the full GitHub repository URL"
            )
            
            # Validate URL format
            url_valid = True
            if repo_url:
                if not repo_url.startswith("https://github.com/"):
                    st.warning("⚠️ Please enter a valid GitHub repository URL")
                    url_valid = False
                elif len(repo_url.split('/')) < 5:
                    st.warning("⚠️ URL should include username and repository name")
                    url_valid = False
                else:
                    st.success("✅ Valid GitHub URL format")
            
            # Generate button
            can_generate = repo_url and url_valid and models_data and models_data.get('available_models')
            
            st.markdown("---")
            
            generate_clicked = st.button(
                "🚀 Generate README with Gemini AI",
                disabled=not can_generate,
                type="primary",
                use_container_width=True,
                help="Generate a professional README using Google Gemini AI" if can_generate else "Please enter a valid repository URL and ensure models are available"
            )
            
            # Generation process (stays in same container)
            if generate_clicked:
                if not repo_url:
                    st.error("Please enter a GitHub repository URL")
                elif not url_valid:
                    st.error("Please enter a valid GitHub repository URL")
                else:
                    # Determine which model to use
                    model_to_use = None if selected_model == "Auto (Best Recommended)" else selected_model
                    
                    # Show loading state
                    st.info("🤖 **Gemini AI is analyzing your repository and generating README...**", icon="⏳")
                    
                    # Progress bar and status
                    progress_bar = st.progress(0, text="Starting generation...")
                    
                    # Simulate progress updates
                    progress_steps = [
                        ("🔍 Connecting to GitHub...", 12),
                        ("📥 Fetching repository contents...", 25),
                        ("📊 Analyzing code structure...", 37),
                        ("🤖 Gemini AI processing...", 50),
                        ("📝 Generating documentation...", 62),
                        ("✨ Finalizing README...", 75),
                        ("🎯 Optimizing content...", 87),
                        ("📋 Preparing output...", 100)
                    ]
                    
                    for step_text, progress_val in progress_steps:
                        progress_bar.progress(progress_val, text=step_text)
                        time.sleep(0.6)
                    
                    # Make the API call
                    result = generate_readme(repo_url, model_to_use)
                    progress_bar.progress(100, text="✅ Generation complete!")
                    
                    # Store result in session state
                    st.session_state.readme_result = result
                    st.session_state.show_results = True
                    
                    # Handle results
                    if "error" in result:
                        st.error(f"❌ **Error:** {result['error']}", icon="🚨")
                        
                        # Show troubleshooting tips
                        with st.expander("🔧 Troubleshooting Tips", expanded=True):
                            st.markdown("""
                            **Common issues and solutions:**
                            
                            🔍 **Repository not found**  
                            Check if the URL is correct and the repository is public
                            
                            ⏰ **Timeout error**  
                            Try again - large repositories may take time to process
                            
                            🔑 **API error**  
                            Ensure your Gemini API key is valid and has sufficient quota
                            
                            🤖 **Model error**  
                            Try refreshing models or selecting a different one
                            """)
                    else:
                        # Success with balloons
                        st.balloons()
                        st.success("🎉 **README generated successfully with Gemini AI!**", icon="✅")
                        
                        # Navigation banner to results
                        st.success("📋 **Scroll down to see your generated README results!** ⬇️", icon="🎉")
    
    with main_col2:
        st.header("ℹ️ Instructions", divider="blue")
        
        # Instructions in numbered steps
        with st.container(border=True):
            st.markdown("""
            **Step-by-step guide:**
            
            1️⃣ **Enter Repository URL**  
            Paste the GitHub repository URL
            
            2️⃣ **Choose Gemini Model**  
            Select a specific model or use auto-selection
            
            3️⃣ **Generate**  
            Click the generate button and wait for AI processing
            
            4️⃣ **Download/Copy**  
            Get your professionally generated README
            """)
        
        # Features highlight
        st.subheader("✨ Powered by Google Gemini AI")
        features = [
            "🔍 Advanced code analysis",
            "📝 Professional documentation generation", 
            "📊 Multiple output formats",
            "🎯 Smart content optimization"
        ]
        
        for feature in features:
            st.write(feature)
        
        # Supported file types
        with st.expander("📁 Supported File Types"):
            file_types = [
                "Python (.py)", "JavaScript (.js, .jsx)", "TypeScript (.ts, .tsx)",
                "JSON (.json)", "HTML (.html)", "CSS (.css)", "Go (.go)",
                "Java (.java)", "C/C++ (.c, .cpp, .h)", "PHP (.php)",
                "Ruby (.rb)", "Swift (.swift)", "Kotlin (.kt)",
                "YAML (.yml, .yaml)", "Requirements (requirements.txt)"
            ]
            
            for file_type in file_types:
                st.write(f"• {file_type}")
        
        # Processing limits
        with st.expander("📋 Processing Limits"):
            limits = [
                ("Max files", "20 per repository"),
                ("Max file size", "10 MB per file"),
                ("Max total size", "50 MB per repository"),
                ("Timeout", "2 minutes per request")
            ]
            
            for limit_name, limit_value in limits:
                col1, col2 = st.columns([1, 1])
                with col1:
                    st.write(f"**{limit_name}:**")
                with col2:
                    st.write(limit_value)
    
    # Results container (separate from generation)
    if st.session_state.show_results and st.session_state.readme_result:
        st.divider()
        
        results_container = st.container()
        with results_container:
            result = st.session_state.readme_result
            
            if "error" not in result:
                st.header("📋 Generated README Results", divider="rainbow")
                
                # Display and download options
                readme_content = result.get('readme', '')
                
                if readme_content:
                    # Tabs for different views
                    tab1, tab2, tab3 = st.tabs(["👀 **Preview**", "💾 **Download**", "📄 **Raw HTML**"])
                    
                    with tab1:
                        st.info("📋 **README Preview** - This is how your README will look when rendered", icon="👀")
                        
                        # Display HTML content in container
                        with st.container(border=True):
                            st.components.v1.html(
                                f"""
                                <div style='
                                    max-height: 600px; 
                                    overflow-y: auto; 
                                    padding: 1.5rem; 
                                    background-color: white;
                                    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
                                '>
                                    {readme_content}
                                </div>
                                """,
                                height=650,
                                scrolling=True
                            )
                    
                    with tab2:
                        st.info("💾 **Download Options** - Choose your preferred format", icon="📥")
                        
                        # Create download buttons
                        col1, col2, col3 = st.columns(3)
                        
                        with col1:
                            st.markdown("**📄 HTML File**")
                            st.caption("Styled HTML with CSS")
                            # Download as HTML
                            html_content = f"""<!DOCTYPE html>
                                            <html lang="en">
                                            <head>
                                                <meta charset="UTF-8">
                                                <meta name="viewport" content="width=device-width, initial-scale=1.0">
                                                <title>README</title>
                                                <style>
                                                    body {{ font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; line-height: 1.6; margin: 2rem; }}
                                                    h1, h2, h3 {{ color: #333; }}
                                                    pre {{ background-color: #f4f4f4; padding: 1rem; border-radius: 0.3rem; overflow-x: auto; }}
                                                    code {{ background-color: #f4f4f4; padding: 0.2rem 0.4rem; border-radius: 0.2rem; }}
                                                    table {{ border-collapse: collapse; width: 100%; }}
                                                    th, td {{ border: 1px solid #ddd; padding: 0.5rem; text-align: left; }}
                                                    th {{ background-color: #f2f2f2; }}
                                                </style>
                                            </head>
                                            <body>
                                            {readme_content}
                                            </body>
                                            </html>"""
                            st.download_button(
                                label="Download HTML",
                                data=html_content,
                                file_name="README.html",
                                mime="text/html",
                                use_container_width=True
                            )
                        
                        with col2:
                            st.markdown("**📝 Markdown File**")
                            st.caption("Plain text format")
                            # Download as plain text (stripped HTML)
                            import re
                            plain_text = re.sub('<[^<]+?>', '', readme_content)
                            plain_text = re.sub(r'\s+', ' ', plain_text).strip()
                            # Add some basic formatting back
                            plain_text = plain_text.replace('# ', '\n# ').replace('## ', '\n## ').replace('### ', '\n### ')
                            st.download_button(
                                label="Download Markdown",
                                data=plain_text,
                                file_name="README.md",
                                mime="text/markdown",
                                use_container_width=True
                            )
                        
                        with col3:
                            st.markdown("**🔤 Raw HTML**")
                            st.caption("HTML content only")
                            # Download raw HTML
                            st.download_button(
                                label="Download Raw HTML",
                                data=readme_content,
                                file_name="README_raw.html",
                                mime="text/html",
                                use_container_width=True
                            )
                    
                    with tab3:
                        st.info("📄 **Raw HTML Content** - Copy this content for use in your projects", icon="📋")
                        
                        # Text area with content
                        st.text_area(
                            "HTML Content:",
                            value=readme_content,
                            height=400,
                            help="Copy this HTML content and paste it wherever needed",
                            label_visibility="collapsed"
                        )
                        
                        # Additional options
                        col1, col2= st.columns(2)
                        with col1:
                            if st.button("📋 How to Copy", use_container_width=True):
                                st.toast("Use Ctrl+A to select all, then Ctrl+C to copy!", icon="💡")
                        with col2:
                            if st.button("🔄 Generate New README", type="secondary", use_container_width=True):
                                st.session_state.readme_result = None
                                st.session_state.show_results = False
                                st.rerun()

if __name__ == "__main__":
    main()