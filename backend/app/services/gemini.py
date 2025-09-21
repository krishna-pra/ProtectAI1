import requests
import base64
import os
from PIL import image 

def is_image_large(file_path, max_size_mb=4):
  return os.path.getsize(file_path) > (max_size_mb * 1024 * 1024)

def encode_image(file_path):
   with open(file_path, "rb") as image_file:
        return base64.b64encode(image_file.read()).decode('utf-8')
   
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
GEMINI_URL = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-pro-vision:generateContent?key={GEMINI_API_KEY}"

def fingerprint_image(file_path):
    if is_image_large(file_path):
        return {"error": "Image file is too large for API."}
 
    headers = {"Content-Type": "application/json"}
    base64_image = encode_image(file_path)
     
    payload = {
         "contents": [{
             "parts": [
                 {"text": "Generate a unique, descriptive fingerprint or perceptual hash for this image. Output in JSON format with a single key 'fingerprint'."},
                 {"inline_data": {"mime_type": "image/jpeg", "data": base64_image}}
             ]
         }]
     }
    response = requests.post(GEMINI_URL, headers=headers, json=payload)
    response_json = response.json()
    return response_json.get("candidates")[0]["content"]["parts"][0]["text"]

def analyze_misuse(file_path):
    if is_image_large(file_path):
        return {"error": "Image file is too large for API."}
 
    headers = {"Content-Type": "application/json"}
    base64_image = encode_image(file_path)
 
    payload = {
         "contents": [{
             "parts": [
                 {"text": "Analyze this image for potential misuse, manipulation, or deepfake characteristics. Provide a likelihood score from 0.0 to 1.0. Respond in JSON format with a 'misuse_score' key and a 'summary' key explaining your reasoning."},
                 {"inline_data": {"mime_type": "image/jpeg", "data": base64_image}}
             ]
         }]
     }
    response = requests.post(GEMINI_URL, headers=headers, json=payload)
    response_json = response.json()
    return response_json.get("candidates")[0]["content"]["parts"][0]["text"]