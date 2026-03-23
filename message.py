import requests
import json
import os

def send_to_discord(titulo, desarrollo, imagen_file=None):
    # PON AQUÍ TU URL DE DISCORD
    WEBHOOK_URL = os.getenv("discord_webhook")
    if WEBHOOK_URL == "none":
        print("la variable de entorno de la webhook de discord no esta creada o no esta cargada")
    
    payload = {
        "embeds": [{
            "title": f"📥 TRANSMISIÓN RECIBIDA: {titulo}",
            "description": desarrollo,
            "color": 65535, # Color Cyan
            "footer": {"text": "CyberStore Relay System"}
        }]
    }

    try:
        if imagen_file:
            files = {
                'payload_json': (None, json.dumps(payload), 'application/json'),
                'file': (imagen_file.filename, imagen_file.read(), imagen_file.content_type)
            }
            # Cambiamos el payload para que Discord sepa que hay un adjunto
            payload["embeds"][0]["image"] = {"url": f"attachment://{imagen_file.filename}"}
            files['payload_json'] = (None, json.dumps(payload), 'application/json')
            
            response = requests.post(WEBHOOK_URL, files=files)
        else:
            response = requests.post(WEBHOOK_URL, json=payload)
            
        return response.status_code in [200, 204], "Señal enviada correctamente."
    except Exception as e:
        return False, f"Error en el enlace: {str(e)}"
    
