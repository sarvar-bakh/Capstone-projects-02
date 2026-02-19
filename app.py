import streamlit as st
import openai
import os
import tempfile
import base64
from PIL import Image
import io
from dotenv import load_dotenv
import time
import json

# Load environment variables
load_dotenv()

# Set page configuration
st.set_page_config(
    page_title="Voice to Image Generator",
    page_icon="🎨",
    layout="wide"
)

# Initialize session state
if 'audio_file' not in st.session_state:
    st.session_state.audio_file = None
if 'transcript' not in st.session_state:
    st.session_state.transcript = ""
if 'image_prompt' not in st.session_state:
    st.session_state.image_prompt = ""
if 'generated_image' not in st.session_state:
    st.session_state.generated_image = None
if 'logs' not in st.session_state:
    st.session_state.logs = []


def log_message(message):
    """Add message to logs and print to console"""
    timestamp = time.strftime("%Y-%m-%d %H:%M:%S")
    log_entry = f"[{timestamp}] {message}"
    st.session_state.logs.append(log_entry)
    print(log_entry)


def transcribe_audio(audio_file_path):
    """Transcribe audio using Whisper API"""
    try:
        log_message("Starting audio transcription...")
        with open(audio_file_path, "rb") as audio_file:
            transcript = openai.audio.transcriptions.create(
                model="whisper-1",
                file=audio_file
            )
        log_message(f"Transcription successful: {transcript.text[:50]}...")
        return transcript.text
    except Exception as e:
        log_message(f"Transcription error: {str(e)}")
        raise


def generate_image_prompt(transcript):
    """Convert transcript to detailed image prompt using GPT"""
    try:
        log_message("Generating image prompt from transcript...")

        system_prompt = """You are a prompt engineer for image generation. 
        Convert the user's voice message into a detailed, descriptive prompt for DALL-E 3.
        Include details about: 
        1. Main subject and composition
        2. Style (photorealistic, cartoon, painting, etc.)
        3. Colors and lighting
        4. Mood and atmosphere
        5. Any specific details mentioned
        Make the prompt vivid and descriptive."""

        response = openai.chat.completions.create(
            model="gpt-4",
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": transcript}
            ],
            temperature=0.7,
            max_tokens=300
        )

        prompt = response.choices[0].message.content
        log_message(f"Image prompt generated: {prompt[:50]}...")
        return prompt
    except Exception as e:
        log_message(f"Prompt generation error: {str(e)}")
        raise


def generate_image(prompt):
    """Generate image using DALL-E 3"""
    try:
        log_message("Generating image with DALL-E 3...")

        response = openai.images.generate(
            model="dall-e-3",
            prompt=prompt,
            size="1024x1024",
            quality="standard",
            n=1
        )

        image_url = response.data[0].url
        log_message("Image generated successfully")
        return image_url
    except Exception as e:
        log_message(f"Image generation error: {str(e)}")
        raise


def main():
    # Title and description
    st.title("🎤 Voice to Image Generator")
    st.markdown("""
    Convert your voice message into a beautiful AI-generated image!

    **Workflow:**
    1. Upload your voice message (audio file)
    2. AI transcribes your message
    3. GPT creates a detailed image prompt
    4. DALL-E 3 generates the image
    """)

    # Sidebar for API configuration
    with st.sidebar:
        st.header("⚙️ Configuration")

        api_key = st.text_input(
            "OpenAI API Key",
            type="password",
            value=os.getenv("OPENAI_API_KEY", "")
        )

        if api_key:
            openai.api_key = api_key
            os.environ["OPENAI_API_KEY"] = api_key
            st.success("✅ API Key set")
        else:
            st.warning("⚠️ Please enter your OpenAI API Key")

        st.divider()

        st.header("📊 Model Information")
        st.markdown("""
        **Models Used:**
        - 🎤 Whisper-1: Audio transcription
        - 🧠 GPT-4: Prompt generation
        - 🎨 DALL-E 3: Image generation
        """)

    # Main content area
    col1, col2 = st.columns([1, 1])

    with col1:
        st.header("📁 Step 1: Upload Audio File")

        # File upload
        st.subheader("Upload Your Audio File")
        uploaded_file = st.file_uploader("Choose an audio file", type=['wav', 'mp3', 'm4a', 'ogg'])

        if uploaded_file:
            # Save uploaded file
            with tempfile.NamedTemporaryFile(delete=False, suffix='.wav') as tmp_file:
                tmp_file.write(uploaded_file.read())
                st.session_state.audio_file = tmp_file.name
            st.success("✅ Audio file uploaded successfully!")
            st.audio(uploaded_file)

        # Process audio button
        if st.session_state.audio_file and st.button("🚀 Process Audio", type="primary"):
            with st.spinner("Processing audio..."):
                try:
                    # Step 1: Transcribe
                    st.session_state.transcript = transcribe_audio(st.session_state.audio_file)

                    # Step 2: Generate prompt
                    st.session_state.image_prompt = generate_image_prompt(st.session_state.transcript)

                    # Step 3: Generate image
                    image_url = generate_image(st.session_state.image_prompt)
                    st.session_state.generated_image = image_url

                    st.success("✅ All steps completed successfully!")

                except Exception as e:
                    st.error(f"❌ Error: {str(e)}")
                    log_message(f"Processing error: {str(e)}")

    with col2:
        st.header("📝 Step 2: View Results")

        # Display transcript
        if st.session_state.transcript:
            st.subheader("📄 Transcript")
            st.info(st.session_state.transcript)

        # Display image prompt
        if st.session_state.image_prompt:
            st.subheader("🎨 Generated Image Prompt")
            st.text_area("Prompt for DALL-E 3:", st.session_state.image_prompt, height=150)

        # Display generated image
        if st.session_state.generated_image:
            st.subheader("🖼️ Generated Image")
            st.image(st.session_state.generated_image, caption="AI Generated Image", use_container_width=True)

            # Download button for image
            try:
                import requests
                response = requests.get(st.session_state.generated_image)
                img_bytes = io.BytesIO(response.content)

                st.download_button(
                    label="📥 Download Image",
                    data=img_bytes,
                    file_name="generated_image.png",
                    mime="image/png"
                )
            except Exception as e:
                log_message(f"Image download error: {str(e)}")

    # Logs section
    st.divider()
    st.header("📋 System Logs")

    with st.expander("View Detailed Logs", expanded=True):
        for log in reversed(st.session_state.logs[-10:]):  # Show last 10 logs
            st.code(log, language=None)

    # Clear button
    if st.button("Clear All"):
        st.session_state.clear()
        st.rerun()


if __name__ == "__main__":
    # Check for API key
    if not os.getenv("OPENAI_API_KEY"):
        st.warning("⚠️ Please set your OpenAI API key in the sidebar")

    main()