import streamlit as st
import requests
import json
import os
import time
import io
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

# Custom CSS for better styling
st.markdown("""
<style>
    .main-header {
        text-align: center;
        padding: 1rem 0;
        margin-bottom: 2rem;
    }
    .stButton > button {
        width: 100%;
        height: 3rem;
        font-size: 1.1rem;
        font-weight: 600;
    }
    .success-message {
        padding: 1rem;
        border-radius: 0.5rem;
        background-color: #d4edda;
        border: 1px solid #c3e6cb;
        color: #155724;
        margin: 1rem 0;
    }
    .error-message {
        padding: 1rem;
        border-radius: 0.5rem;
        background-color: #f8d7da;
        border: 1px solid #f5c6cb;
        color: #721c24;
        margin: 1rem 0;
    }
    .info-box {
        padding: 1rem;
        border-radius: 0.5rem;
        background-color: #e7f3ff;
        border: 1px solid #b8daff;
        color: #004085;
        margin: 1rem 0;
    }
</style>
""", unsafe_allow_html=True)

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

def download_text_file(content, filename="README.md"):
    """Create a downloadable text file"""
    return io.BytesIO(content.encode('utf-8'))

def main():
    # Header
    st.markdown('<div class="main-header">', unsafe_allow_html=True)
    st.title("📝 README Generator")
    st.markdown("*Generate professional README files from GitHub repositories using AI*")
    st.markdown('</div>', unsafe_allow_html=True)
    
    # Check backend health
    if not check_backend_health():
        st.markdown('<div class="error-message">', unsafe_allow_html=True)
        st.error("❌ Backend server is not running! Please start the Flask backend on http://localhost:5000")
        st.markdown('</div>', unsafe_allow_html=True)
        st.stop()
    
    # Sidebar for configuration
    with st.sidebar:
        st.header("⚙️ Configuration")
        
        # Get available models
        models_data = get_available_models()
        
        if models_data:
            st.success(f"✅ Connected to backend")
            st.write(f"**Available Models:** {models_data['total_models']}")
            
            # Model selection
            model_options = ["Auto (Recommended)"] + models_data['available_models']
            selected_model = st.selectbox(
                "Choose AI Model:",
                model_options,
                help="Select 'Auto' to use the best recommended model automatically"
            )
            
            # Show model info
            if selected_model != "Auto (Recommended)" and models_data.get('model_info'):
                model_info = models_data['model_info'].get(selected_model, {})
                st.info(f"**Provider:** {model_info.get('provider', 'Unknown')}")
            
            # Model refresh button
            if st.button("🔄 Refresh Models"):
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
            st.error("❌ Cannot connect to backend")
            selected_model = None
    
    # Main content area
    col1, col2 = st.columns([1, 1])
    
    with col1:
        st.header("🔗 Repository Input")
        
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
        generate_clicked = st.button(
            "🚀 Generate README",
            disabled=not (repo_url and url_valid and models_data),
            type="primary"
        )
    
    with col2:
        st.header("ℹ️ Instructions")
        st.markdown("""
        1. **Enter Repository URL**: Paste the GitHub repository URL
        2. **Choose Model**: Select an AI model or use auto-selection
        3. **Generate**: Click the generate button and wait for processing
        4. **Download/Copy**: Get your README file when ready
        
        **Supported file types:**
        - Python, JavaScript, TypeScript, JSON
        - HTML, CSS, Go, Java, C/C++
        - PHP, Ruby, Swift, Kotlin
        - Configuration files (YAML, requirements.txt, etc.)
        """)
    
    # Generation process
    if generate_clicked:
        if not repo_url:
            st.error("Please enter a GitHub repository URL")
        elif not url_valid:
            st.error("Please enter a valid GitHub repository URL")
        else:
            # Determine which model to use
            model_to_use = None if selected_model == "Auto (Recommended)" else selected_model
            
            # Show loading state
            with st.spinner("🔄 Generating README... This may take a few minutes."):
                progress_bar = st.progress(0)
                status_text = st.empty()
                
                # Simulate progress updates
                for i in range(10):
                    progress_bar.progress((i + 1) * 10)
                    if i < 3:
                        status_text.text("📥 Fetching repository contents...")
                    elif i < 7:
                        status_text.text("🤖 AI is analyzing your code...")
                    else:
                        status_text.text("📝 Generating README content...")
                    time.sleep(0.5)
                
                # Make the API call
                result = generate_readme(repo_url, model_to_use)
                progress_bar.progress(100)
                status_text.text("✅ Generation complete!")
            
            # Clear progress indicators
            progress_bar.empty()
            status_text.empty()
            
            # Handle results
            if "error" in result:
                st.error(f"❌ Error: {result['error']}")
            else:
                st.success("🎉 README generated successfully!")
                
                # Show generation info
                with st.expander("📊 Generation Details", expanded=False):
                    col1, col2, col3 = st.columns(3)
                    with col1:
                        st.metric("Model Used", result.get('model_used', 'Unknown'))
                    with col2:
                        st.metric("Provider", result.get('provider', 'Unknown'))
                    with col3:
                        recommended = "✅" if result.get('is_recommended', False) else "⚪"
                        st.metric("Recommended", recommended)
                
                # Display and download options
                readme_content = result.get('readme', '')
                
                if readme_content:
                    # Tabs for different views
                    tab1, tab2, tab3 = st.tabs(["📋 Preview", "💾 Download", "📄 Raw Content"])
                    
                    with tab1:
                        st.subheader("README Preview")
                        # Display HTML content
                        st.components.v1.html(
                            f"<div style='max-height: 600px; overflow-y: auto; padding: 1rem; border: 1px solid #ddd; border-radius: 0.5rem;'>{readme_content}</div>",
                            height=650,
                            scrolling=True
                        )
                    
                    with tab2:
                        st.subheader("Download Options")
                        
                        # Create download buttons
                        col1, col2 = st.columns(2)
                        
                        with col1:
                            # Download as HTML
                            html_content = f"<!DOCTYPE html>\n<html>\n<head>\n<title>README</title>\n</head>\n<body>\n{readme_content}\n</body>\n</html>"
                            st.download_button(
                                label="📄 Download as HTML",
                                data=html_content,
                                file_name="README.html",
                                mime="text/html"
                            )
                        
                        with col2:
                            # Download as plain text (stripped HTML)
                            import re
                            plain_text = re.sub('<[^<]+?>', '', readme_content)
                            plain_text = re.sub(r'\s+', ' ', plain_text).strip()
                            st.download_button(
                                label="📝 Download as Text",
                                data=plain_text,
                                file_name="README.txt",
                                mime="text/plain"
                            )
                    
                    with tab3:
                        st.subheader("Raw HTML Content")
                        st.text_area(
                            "Copy the content below:",
                            value=readme_content,
                            height=400,
                            help="You can copy this HTML content and paste it wherever needed"
                        )
                        
                        # Copy button (using JavaScript)
                        copy_button = st.button("📋 Copy to Clipboard")
                        if copy_button:
                            st.write("Content copied! (Use Ctrl+C to copy from the text area above)")

if __name__ == "__main__":
    main()
