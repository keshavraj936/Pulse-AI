import os
import gradio as gr
from dotenv import load_dotenv
import logging

from think import encode_image, analyze_image_with_query
from assistant_voice import text_to_speech_with_gtts_old

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

# Load environment variables
load_dotenv()

# Check for required API key
if not os.getenv("GROQ_API_KEY"):
    raise ValueError("GROQ_API_KEY is missing! Please check your .env file.")

system_prompt = """You have to act as a professional doctor, I know you are not but this is for learning purposes.
            What's in this image? Do you find anything wrong with it medically?
            If you make a differential, suggest some remedies for them. Do not add any numbers or special characters in 
            your response. Your response should be in one long paragraph. Also, always answer as if you are answering a real person.
            Do not say 'In the image I see' but say 'With what I see, I think you have ....'
            Do not respond as an AI model in markdown. Your answer should mimic that of an actual doctor, not an AI bot.
            Keep your answer concise (max 2 sentences). No preamble, start your answer right away please."""

MODEL = "llama-3.3-70b-versatile"

def process_input(question_text, image_file_path):
    try:
        logging.info("Processing input...")
        speech_to_text_output = question_text if question_text else "No question provided."
        assistant_response = "Image not provided."

        # Process image if provided
        if image_file_path:
            logging.info("Encoding image...")
            encoded_image = encode_image(image_file_path)
            logging.info("Analyzing image with AI...")
            assistant_response = analyze_image_with_query(speech_to_text_output, encoded_image, MODEL, system_prompt=system_prompt)

        # Convert assistant response to speech
        logging.info("Converting text to speech...")
        output_audio_path = "assistant_response.mp3"
        text_to_speech_with_gtts_old(assistant_response, output_audio_path)

        logging.info("Processing completed successfully.")
        return speech_to_text_output, assistant_response, output_audio_path

    except Exception as e:
        error_message = f"An error occurred: {str(e)}"
        logging.error(error_message)
        return "Error processing input", error_message, None

# ─── Custom CSS ───
custom_css = """
/* ── Import Google Font ── */
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap');

/* ── Global Reset ── */
* { font-family: 'Inter', sans-serif !important; }

/* ── Hide Gradio footer ── */
footer { display: none !important; }

/* ── Body Background ── */
.gradio-container {
    background: #f8fafb !important;
    min-height: 100vh;
}

/* ── Hero Banner ── */
.hero-banner {
    background: linear-gradient(135deg, #0f766e 0%, #14b8a6 100%);
    border-radius: 16px;
    padding: 32px 28px;
    text-align: center;
    margin-bottom: 20px;
    box-shadow: 0 2px 12px rgba(15, 118, 110, 0.12);
}
.hero-title {
    font-size: 1.8rem;
    font-weight: 700;
    color: #ffffff;
    margin: 0 0 6px 0;
    letter-spacing: -0.5px;
}
.hero-subtitle {
    font-size: 0.9rem;
    font-weight: 400;
    color: rgba(255, 255, 255, 0.85);
    margin: 0;
    line-height: 1.5;
}

/* ── Card Containers ── */
.card-section {
    background: #ffffff;
    border-radius: 14px;
    padding: 24px;
    box-shadow: 0 1px 4px rgba(0, 0, 0, 0.06);
    border: 1px solid #e5e7eb;
    transition: box-shadow 0.3s ease;
}
.card-section:hover {
    box-shadow: 0 2px 8px rgba(0, 0, 0, 0.08);
}
.section-label {
    font-size: 0.8rem;
    font-weight: 600;
    text-transform: uppercase;
    letter-spacing: 1.5px;
    color: #0f766e;
    margin-bottom: 16px;
    display: flex;
    align-items: center;
    gap: 8px;
}

/* ── Input Styling ── */
.gradio-container textarea,
.gradio-container input[type="text"] {
    border-radius: 14px !important;
    border: 2px solid #e2e8f0 !important;
    padding: 14px 18px !important;
    font-size: 0.95rem !important;
    transition: all 0.3s ease !important;
    background: #f8fafc !important;
}
.gradio-container textarea:focus,
.gradio-container input[type="text"]:focus {
    border-color: #0f766e !important;
    box-shadow: 0 0 0 3px rgba(15, 118, 110, 0.15) !important;
    background: #ffffff !important;
}

/* ── Image Upload Area ── */
.gradio-container .image-container,
.gradio-container [data-testid="image"] {
    border-radius: 16px !important;
    border: 2px dashed #cbd5e1 !important;
    transition: all 0.3s ease !important;
}
.gradio-container .image-container:hover,
.gradio-container [data-testid="image"]:hover {
    border-color: #0f766e !important;
    background: rgba(15, 118, 110, 0.03) !important;
}

/* ── Rounded Buttons ── */
.gradio-container button {
    border-radius: 50px !important;
    font-weight: 600 !important;
    font-size: 0.95rem !important;
    padding: 12px 36px !important;
    transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1) !important;
    text-transform: none !important;
    letter-spacing: 0.3px !important;
}
/* Primary Button */
.gradio-container button.primary {
    background: linear-gradient(135deg, #0f766e 0%, #0ea5e9 100%) !important;
    color: #ffffff !important;
    border: none !important;
    box-shadow: 0 4px 16px rgba(15, 118, 110, 0.3) !important;
}
.gradio-container button.primary:hover {
    transform: translateY(-2px) !important;
    box-shadow: 0 8px 24px rgba(15, 118, 110, 0.4) !important;
}
.gradio-container button.primary:active {
    transform: translateY(0) !important;
}
/* Secondary/Clear Button */
.gradio-container button.secondary {
    background: transparent !important;
    color: #0f766e !important;
    border: 2px solid #0f766e !important;
}
.gradio-container button.secondary:hover {
    background: rgba(15, 118, 110, 0.08) !important;
    transform: translateY(-1px) !important;
}

/* ── Output Textbox ── */
.response-box textarea {
    background: linear-gradient(135deg, #f0fdfa, #f0f9ff) !important;
    border: 2px solid #99f6e4 !important;
    border-radius: 14px !important;
    padding: 18px !important;
    font-size: 0.95rem !important;
    line-height: 1.7 !important;
    color: #1e293b !important;
}

/* ── Audio Player ── */
.gradio-container audio {
    border-radius: 50px !important;
    width: 100% !important;
}

/* ── Labels ── */
.gradio-container label span {
    font-weight: 600 !important;
    color: #1e293b !important;
    font-size: 0.9rem !important;
}

/* ── Custom Loading Animation ── */
.gradio-container .progress-bar {
    background: linear-gradient(135deg, #0f766e, #0ea5e9) !important;
    border-radius: 50px !important;
}
@keyframes pulse-glow {
    0%, 100% { box-shadow: 0 0 0 0 rgba(14, 165, 233, 0.4); }
    50% { box-shadow: 0 0 0 12px rgba(14, 165, 233, 0); }
}
.gradio-container .generating {
    border: none !important;
    background: rgba(15, 118, 110, 0.06) !important;
    border-radius: 14px !important;
    animation: pulse-glow 2s ease-in-out infinite !important;
}
.gradio-container .eta-bar {
    background: linear-gradient(135deg, #0f766e, #0ea5e9) !important;
    border-radius: 50px !important;
    height: 3px !important;
}

/* ── Status Indicator ── */
.status-badge {
    display: inline-flex;
    align-items: center;
    gap: 6px;
    background: rgba(15, 118, 110, 0.1);
    color: #0f766e;
    padding: 6px 14px;
    border-radius: 50px;
    font-size: 0.8rem;
    font-weight: 500;
}
.status-dot {
    width: 8px;
    height: 8px;
    background: #10b981;
    border-radius: 50%;
    animation: blink 2s ease-in-out infinite;
}
@keyframes blink {
    0%, 100% { opacity: 1; }
    50% { opacity: 0.3; }
}
"""

# ─── Build the Gradio Blocks UI ───
with gr.Blocks(css=custom_css, analytics_enabled=False, title="AI Image Analysis") as app:

    # Hero Banner
    gr.HTML("""
        <div class="hero-banner">
            <h1 class="hero-title">AI Image Analysis</h1>
            <p class="hero-subtitle">
                Upload an image and ask a question — get intelligent insights with text and voice.
            </p>
        </div>
    """)

    # Status badge
    gr.HTML("""
        <div style="text-align: center; margin-bottom: 20px;">
            <span class="status-badge">
                <span class="status-dot"></span>
                System Online — Ready to Assist
            </span>
        </div>
    """)

    with gr.Row(equal_height=False):
        # ── Left Column: Inputs ──
        with gr.Column(scale=1):
            gr.HTML('<div class="section-label">Your Input</div>')
            with gr.Group(elem_classes="card-section"):
                question_input = gr.Textbox(
                    lines=3,
                    placeholder="Ask a question about the image...",
                    label="Your Question",
                    elem_id="question-input"
                )
                image_input = gr.Image(
                    type="filepath",
                    label="Upload Image",
                    elem_id="image-input"
                )

            with gr.Row():
                clear_btn = gr.ClearButton(
                    value="🔄 Clear",
                    elem_classes="secondary"
                )
                submit_btn = gr.Button(
                    "✨ Analyze",
                    variant="primary",
                    elem_id="submit-btn"
                )

        # ── Right Column: Outputs ──
        with gr.Column(scale=1):
            gr.HTML('<div class="section-label">Response</div>')
            with gr.Group(elem_classes="card-section"):
                question_output = gr.Textbox(
                    label="Question Received",
                    interactive=False,
                    elem_classes="response-box"
                )
                response_output = gr.Textbox(
                    label="Analysis",
                    interactive=False,
                    lines=5,
                    elem_classes="response-box"
                )
                audio_output = gr.Audio(
                    label="🔊 Voice Response",
                    type="filepath",
                    elem_id="audio-output"
                )

    # Wire up events
    submit_btn.click(
        fn=process_input,
        inputs=[question_input, image_input],
        outputs=[question_output, response_output, audio_output]
    )
    clear_btn.add([question_input, image_input, question_output, response_output, audio_output])

    # Disclaimer
    gr.HTML("""
        <div style="text-align: center; margin-top: 20px; padding: 12px;">
            <p style="font-size: 0.72rem; color: #94a3b8;">
                This tool is for informational and educational purposes only.
            </p>
        </div>
    """)

if __name__ == "__main__":
    app.launch(debug=True)
