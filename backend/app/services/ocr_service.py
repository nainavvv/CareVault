import os

import cv2
import numpy as np
import pytesseract
from PIL import Image

try:
    from pdf2image import convert_from_path
except ImportError:  # pragma: no cover
    convert_from_path = None


class OcrService:
    def __init__(self):
        tesseract_cmd = os.getenv("TESSERACT_CMD", "").strip()
        if tesseract_cmd:
            pytesseract.pytesseract.tesseract_cmd = tesseract_cmd

    def extract_text(self, absolute_path, file_type):
        normalized_type = (file_type or "").lower()

        try:
            if normalized_type == "pdf":
                return self._extract_pdf_text(absolute_path)
            return self._extract_image_text(absolute_path)
        except Exception as exc:
            print("OCR ERROR:", str(exc))
            return ""

    def _extract_image_text(self, absolute_path):
        image = cv2.imread(absolute_path)
        if image is None:
            return ""

        grayscale = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        filtered = cv2.GaussianBlur(grayscale, (5, 5), 0)
        _, threshold = cv2.threshold(filtered, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
        text = pytesseract.image_to_string(threshold, config="--psm 6")
        return self._normalize_text(text)

    def _extract_pdf_text(self, absolute_path):
        if convert_from_path:
            try:
                images = convert_from_path(absolute_path, dpi=300)
                pages_text = []

                for index, image in enumerate(images):
                    try:
                        processed_image = self.preprocess_image(image)
                        text = pytesseract.image_to_string(processed_image, config="--psm 6")
                        print(f"PAGE {index + 1} TEXT LENGTH:", len(text))
                        if text.strip():
                            pages_text.append(text)
                    except Exception as page_exc:
                        print(f"OCR PAGE ERROR (page {index + 1}):", str(page_exc))

                merged_text = "\n".join(pages_text)
                return self._normalize_text(merged_text)
            except Exception as exc:
                print("PDF OCR PRIMARY ERROR:", str(exc))

        return self._extract_pdf_text_fallback(absolute_path)

    def _extract_pdf_text_fallback(self, absolute_path):
        pages_text = []

        try:
            image = Image.open(absolute_path)

            while True:
                current_page = image.convert("RGB")
                processed_image = self.preprocess_image(current_page)
                pages_text.append(pytesseract.image_to_string(processed_image, config="--psm 6"))
                image.seek(image.tell() + 1)
        except EOFError:
            return self._normalize_text("\n".join(pages_text))
        except Exception as exc:
            print("PDF OCR FALLBACK ERROR:", str(exc))
            return ""

    @staticmethod
    def preprocess_image(pil_image):
        image_array = np.array(pil_image)
        grayscale = cv2.cvtColor(image_array, cv2.COLOR_RGB2GRAY)
        _, threshold = cv2.threshold(grayscale, 150, 255, cv2.THRESH_BINARY)
        return threshold

    @staticmethod
    def _normalize_text(text):
        lines = [line.strip() for line in (text or "").splitlines() if line.strip()]
        return os.linesep.join(lines)
