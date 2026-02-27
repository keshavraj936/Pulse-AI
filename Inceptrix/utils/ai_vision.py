import os
import base64
from groq import Groq
import ollama

def encode_image(image_path: str) -> str:
    """Encodes an image file to a base64 string."""
    try:
        with open(image_path, "rb") as image_file:
            return base64.b64encode(image_file.read()).decode('utf-8')
    except Exception as e:
        print(f"Error encoding image: {e}")
        return ""

def analyze_image_with_query(query: str, encoded_image: str, model: str = "llama-3.3-70b-versatile", system_prompt: str = None) -> str:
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
            print(f"Vision AI Error (Local): {e}, falling back to Groq Cloud Vision")
            # Fallback to Groq vision
            groq_api_key = os.getenv("GROQ_API_KEY")
            if not groq_api_key:
                return f"AI Vision Analysis currently unavailable. Local model failed and Groq API key is missing. Error: {str(e)}"
            
            try:
                client = Groq(api_key=groq_api_key)
                groq_messages = []
                if system_prompt:
                    groq_messages.append({"role": "system", "content": system_prompt})
                
                groq_messages.append({
                    "role": "user",
                    "content": [
                        {"type": "text", "text": query},
                        {
                            "type": "image_url",
                            "image_url": {
                                "url": f"data:image/jpeg;base64,{encoded_image}"
                            }
                        }
                    ]
                })
                
                chat_completion = client.chat.completions.create(
                    messages=groq_messages, 
                    model="llama-3.2-90b-vision-preview"
                )
                return chat_completion.choices[0].message.content
            except Exception as groq_e:
                return f"AI Vision Analysis failed on both local and cloud fallback. Error: {str(groq_e)}"
        # Text-only via Groq
        groq_api_key = os.getenv("GROQ_API_KEY")
        if not groq_api_key:
            return "Groq API key not configured for AI analysis."
            
        try:
            client = Groq(api_key=groq_api_key)
            messages = []
            if system_prompt:
                messages.append({"role": "system", "content": system_prompt})
                
            messages.append({
                "role": "user",
                "content": query,
            })
            
            chat_completion = client.chat.completions.create(messages=messages, model=model)
            return chat_completion.choices[0].message.content
        except Exception as e:
            return f"API Error: {str(e)}"
