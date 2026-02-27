import os
import base64
from groq import Groq
import ollama
from dotenv import load_dotenv  # Import dotenv

# Load the .env file
load_dotenv()

# Get the GROQ API key from the environment
GROQ_API_KEY = os.getenv("GROQ_API_KEY")  # Use os.getenv instead of os.environ.get

if not GROQ_API_KEY:
    raise ValueError("GROQ_API_KEY is not set in the environment variables. Make sure to create a .env file and load it properly.")

def encode_image(image_path):
    """Encodes an image file to a base64 string."""
    with open(image_path, "rb") as image_file:
        return base64.b64encode(image_file.read()).decode('utf-8')

def analyze_image_with_query(query, encoded_image, model, system_prompt=None):
    """Sends a query to the model for analysis. Uses Groq for text, Ollama for images."""
    if encoded_image:
        # Use local Ollama for vision
        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        
        messages.append({
            "role": "user",
            "content": query,
            "images": [encoded_image]
        })
        
        try:
            response = ollama.chat(
                model='llava',
                messages=messages,
            )
            return response['message']['content']
        except Exception as e:
            return f"Error connecting to local Ollama vision model: {str(e)}\n\nPlease ensure Ollama is installed and running, and you have pulled the model with: ollama run llava"
    else:
        # Use Groq for text-only requests (faster)
        client = Groq(api_key=GROQ_API_KEY)
        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
            
        messages.append({
            "role": "user",
            "content": query,
        })
        
        chat_completion = client.chat.completions.create(messages=messages, model=model)
        return chat_completion.choices[0].message.content

# Example usage
# encoded_image = encode_image("image.png")
# model = "llama-3.2-90b-vision-preview"
# result = analyze_image_with_query("What is this disease?", encoded_image, model)
# print(result)
