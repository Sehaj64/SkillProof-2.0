import google.generativeai as genai

def denoise_text(text: str, api_key: str, endpoint: str, model: str) -> str:
    """
    Removes corporate fluff, boilerplate, and irrelevant noise from technical text.
    Demonstrates 'Robust Signal Extraction' for enterprise RAG pipelines.
    """
    if not text.strip():
        return ""
        
    system = (
        "You are a Data Sanitization Agent. Your task is to isolate technical 'signal' from 'noise'.\n"
        "1. STRIP: Corporate buzzwords, boilerplate legal text, generic soft skills (e.g. 'team player').\n"
        "2. RETAIN: Technical tools, specific project metrics, version numbers, framework names, and architectural descriptions.\n"
        "Output ONLY the cleaned, condensed technical summary. No conversational filler."
    )
    
    try:
        genai.configure(api_key=api_key.strip())
        generative_model = genai.GenerativeModel(
            model_name="gemini-3.5-flash",
            system_instruction=system
        )
        response = generative_model.generate_content(
            f"Denoise this text and isolate the technical signal:\n\n{text[:5000]}",
            generation_config={"temperature": 0.1}
        )
        return response.text.strip()
    except Exception as e:
        # If denoising fails due to API error, return original text to keep flow moving
        print(f"Denoise error: {e}")
        return text
