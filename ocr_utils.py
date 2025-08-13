import pytesseract
from PIL import Image
import tempfile

# Set path if needed: pytesseract.pytesseract.tesseract_cmd = r"<full_path_to_tesseract>"

def extract_text_from_image(uploaded_file) -> str:
    uploaded_file.file.seek(0)  # Reset pointer to start
    with tempfile.NamedTemporaryFile(delete=False) as tmp_file:
        tmp_file.write(uploaded_file.file.read())
        tmp_file.flush()
        image = Image.open(tmp_file.name)
        text = pytesseract.image_to_string(image)
    return text

