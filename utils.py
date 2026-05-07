import base64

def encode_image(image_path: str) -> str:
    """Lê um arquivo de imagem e retorna a string Base64."""
    with open(image_path, "rb") as image_file:
        return base64.b64encode(image_file.read()).decode('utf-8')