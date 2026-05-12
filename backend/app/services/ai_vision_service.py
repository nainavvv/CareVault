import base64
import json
import mimetypes
import re
import time
import urllib.error
import urllib.request

from flask import current_app

from app.utils.errors import AppError


class AiVisionService:
    max_retries = 3
    retry_backoff_seconds = 2

    def is_configured(self):
        provider = current_app.config["AI_PROVIDER"].strip().lower()
        api_key = current_app.config["GEMINI_API_KEY"].strip()
        return provider == "gemini" and bool(api_key)

    def enhance_document(self, absolute_path, file_name):
        provider = current_app.config["AI_PROVIDER"].strip().lower()
        if provider != "gemini":
            raise AppError("AI enhancement not configured", 503)

        api_key = current_app.config["GEMINI_API_KEY"].strip()
        if not api_key:
            raise AppError("AI enhancement not configured", 503)

        mime_type = mimetypes.guess_type(file_name)[0] or "application/octet-stream"
        with open(absolute_path, "rb") as file_handle:
            encoded = base64.b64encode(file_handle.read()).decode("utf-8")

        request_payload = {
            "contents": [
                {
                    "parts": [
                        {"text": self._build_prescription_prompt()},
                        {
                            "inline_data": {
                                "mime_type": mime_type,
                                "data": encoded,
                            }
                        },
                    ]
                }
            ],
            "generationConfig": {
                "responseMimeType": "application/json",
            },
        }

        payload = self._post_json_request(request_payload, api_key)
        return self._parse_response(payload)

    def analyze_prescription_document(self, absolute_path, file_name, extracted_text):
        provider = current_app.config["AI_PROVIDER"].strip().lower()
        if provider != "gemini":
            raise AppError("AI enhancement not configured", 503)

        api_key = current_app.config["GEMINI_API_KEY"].strip()
        if not api_key:
            raise AppError("AI enhancement not configured", 503)

        request_payload = {
            "contents": [
                {
                    "parts": [
                        {"text": self._build_prescription_document_prompt(extracted_text)},
                        self._build_inline_document_part(absolute_path, file_name),
                    ]
                }
            ],
            "generationConfig": {
                "responseMimeType": "application/json",
            },
        }

        payload = self._post_json_request(request_payload, api_key)
        return self._parse_response(payload)

    def analyze_lab_report_text(self, text):
        provider = current_app.config["AI_PROVIDER"].strip().lower()
        if provider != "gemini":
            raise AppError("AI enhancement not configured", 503)

        api_key = current_app.config["GEMINI_API_KEY"].strip()
        if not api_key:
            raise AppError("AI enhancement not configured", 503)

        request_payload = {
            "contents": [
                {
                    "parts": [
                        {"text": self._build_lab_report_prompt(text)},
                    ]
                }
            ],
            "generationConfig": {
                "responseMimeType": "application/json",
            },
        }

        payload = self._post_json_request(request_payload, api_key)
        return self._parse_response(payload)

    def analyze_lab_report_document(self, absolute_path, file_name, extracted_text):
        provider = current_app.config["AI_PROVIDER"].strip().lower()
        if provider != "gemini":
            raise AppError("AI enhancement not configured", 503)

        api_key = current_app.config["GEMINI_API_KEY"].strip()
        if not api_key:
            raise AppError("AI enhancement not configured", 503)

        request_payload = {
            "contents": [
                {
                    "parts": [
                        {"text": self._build_lab_report_document_prompt(extracted_text)},
                        self._build_inline_document_part(absolute_path, file_name),
                    ]
                }
            ],
            "generationConfig": {
                "responseMimeType": "application/json",
            },
        }

        payload = self._post_json_request(request_payload, api_key)
        return self._parse_response(payload)

    def analyze_family_health_data(self, payload_data):
        provider = current_app.config["AI_PROVIDER"].strip().lower()
        if provider != "gemini":
            raise AppError("AI enhancement not configured", 503)

        api_key = current_app.config["GEMINI_API_KEY"].strip()
        if not api_key:
            raise AppError("AI enhancement not configured", 503)

        request_payload = {
            "contents": [
                {
                    "parts": [
                        {"text": self._build_family_insights_prompt(payload_data)},
                    ]
                }
            ],
            "generationConfig": {
                "responseMimeType": "application/json",
            },
        }

        payload = self._post_json_request(request_payload, api_key)
        return self._parse_response(payload)

    def _post_json_request(self, request_payload, api_key):
        endpoint = (
            "https://generativelanguage.googleapis.com/v1beta/models/"
            f"{current_app.config['GEMINI_MODEL']}:generateContent?key={api_key}"
        )

        for attempt in range(1, self.max_retries + 1):
            request = urllib.request.Request(
                endpoint,
                data=json.dumps(request_payload).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST",
            )

            try:
                with urllib.request.urlopen(request, timeout=60) as response:
                    return json.loads(response.read().decode("utf-8"))
            except urllib.error.HTTPError as exc:
                error_body = ""
                try:
                    error_body = exc.read().decode("utf-8", errors="ignore")
                except Exception:
                    error_body = ""

                print("GEMINI HTTP ERROR:", exc.code)
                print("GEMINI HTTP BODY:", error_body[:1000])

                if exc.code == 503 and attempt < self.max_retries:
                    wait_seconds = self.retry_backoff_seconds * attempt
                    print(f"GEMINI RETRYING IN {wait_seconds} SECONDS (attempt {attempt}/{self.max_retries})")
                    time.sleep(wait_seconds)
                    continue

                raise AppError("AI enhancement failed. OCR results are still available.", 502) from exc
            except urllib.error.URLError as exc:
                print("GEMINI URL ERROR:", str(exc))
                raise AppError("AI enhancement failed. OCR results are still available.", 502) from exc

    def _parse_response(self, payload):
        candidates = payload.get("candidates") or []
        if not candidates:
            print("GEMINI EMPTY CANDIDATES:", json.dumps(payload)[:1000])
            raise AppError("AI enhancement failed. OCR results are still available.", 502)

        candidate = candidates[0]
        parts = candidate.get("content", {}).get("parts", [])
        response_text = "".join(part.get("text", "") for part in parts).strip()
        if not response_text:
            print("GEMINI EMPTY TEXT RESPONSE:", json.dumps(candidate)[:1000])
            raise AppError("AI enhancement failed. OCR results are still available.", 502)

        cleaned_text = self._extract_json_text(response_text)
        try:
            return json.loads(cleaned_text)
        except json.JSONDecodeError as exc:
            print("GEMINI JSON PARSE ERROR:", cleaned_text[:1000])
            raise AppError("AI enhancement failed. OCR results are still available.", 502) from exc

    @staticmethod
    def _extract_json_text(response_text):
        cleaned = response_text.strip()
        cleaned = re.sub(r"^```json\s*", "", cleaned, flags=re.IGNORECASE)
        cleaned = re.sub(r"^```\s*", "", cleaned)
        cleaned = re.sub(r"\s*```$", "", cleaned)

        if cleaned.startswith("{") and cleaned.endswith("}"):
            return cleaned

        object_match = re.search(r"\{.*\}", cleaned, flags=re.DOTALL)
        if object_match:
            return object_match.group(0)

        return cleaned

    @staticmethod
    def _build_inline_document_part(absolute_path, file_name):
        mime_type = mimetypes.guess_type(file_name)[0] or "application/octet-stream"
        with open(absolute_path, "rb") as file_handle:
            encoded = base64.b64encode(file_handle.read()).decode("utf-8")

        return {
            "inline_data": {
                "mime_type": mime_type,
                "data": encoded,
            }
        }

    @staticmethod
    def _build_prescription_prompt():
        return (
            "You are extracting medical prescription data from an uploaded health document. "
            "Return only valid JSON with this exact shape: "
            "{\"extracted_text\":\"\","
            "\"medicines\":[{\"form\":\"\",\"medicine_name\":\"\",\"strength\":\"\","
            "\"frequency\":\"\",\"duration\":\"\",\"confidence_score\":0.0}],"
            "\"summary\":\"\",\"doctor_name\":\"\",\"disease\":\"\",\"tests_recommended\":[],"
            "\"risks\":[],\"precautions\":[]}. "
            "Do not include markdown. If uncertain, still include candidate medicines with lower confidence."
        )

    @staticmethod
    def _build_prescription_document_prompt(text):
        return (
            "You are reviewing a prescription image or PDF together with OCR text. "
            "Use the original document to verify medicine legibility and improve accuracy. "
            "Return only valid JSON with this exact shape: "
            "{\"summary\":\"\",\"medicines\":[{\"form\":\"\",\"medicine_name\":\"\",\"strength\":\"\","
            "\"frequency\":\"\",\"duration\":\"\",\"confidence_score\":0.0,\"source_line\":\"\"}],"
            "\"doctor_name\":\"\",\"disease\":\"\",\"tests_recommended\":[],\"risks\":[],\"precautions\":[]}. "
            "Rules: "
            "1. Include only medicines or treatment products that are actually prescribed. "
            "2. Do not include instructions, clinic notes, headings, diagnoses, or follow-up text as medicines. "
            "3. If a medicine name is partly unclear, choose the most legible candidate from the document and reduce confidence. "
            "4. Keep confidence between 0.0 and 1.0. "
            "5. Prefer concise summary language. "
            "6. Return JSON only with no markdown.\n\n"
            f"OCR text for reference:\n{text[:12000]}"
        )

    @staticmethod
    def _build_lab_report_prompt(text):
        return (
            "You are analyzing a medical lab report.\n\n"
            "Extract and return JSON:\n"
            "{\"summary\":\"\",\"abnormalities\":[{\"test_name\":\"\",\"observed_value\":\"\","
            "\"reference_range\":\"\",\"status\":\"\",\"interpretation\":\"\"}],\"recommendations\":[]}\n\n"
            "Rules:\n"
            "- Do NOT diagnose.\n"
            "- Keep language simple.\n"
            "- Focus on abnormal values only.\n"
            "- Include the abnormal test name, value, reference range if present, and level/status.\n"
            "- Return valid JSON only.\n\n"
            f"Lab report OCR text:\n{text[:12000]}"
        )

    @staticmethod
    def _build_lab_report_document_prompt(text):
        return (
            "You are reviewing a medical lab report image or PDF together with OCR text. "
            "Return only valid JSON with this exact shape: "
            "{\"summary\":\"\",\"abnormalities\":[{\"test_name\":\"\",\"observed_value\":\"\","
            "\"reference_range\":\"\",\"status\":\"\",\"interpretation\":\"\"}],\"recommendations\":[]}. "
            "Rules: "
            "1. Include only abnormal or flagged findings. "
            "2. For each abnormality, capture the test name, reported value, reference range if visible, and status such as High, Low, Positive, Negative, Borderline, or Critical. "
            "3. Use the source document to verify numbers and units carefully. "
            "4. Do not diagnose. Keep summary and recommendations simple. "
            "5. Return JSON only with no markdown.\n\n"
            f"OCR text for reference:\n{text[:12000]}"
        )

    @staticmethod
    def _build_family_insights_prompt(payload_data):
        return (
            "Analyze this family health data.\n\n"
            "Return JSON:\n"
            "{\"patterns\":[],\"risks\":[],\"suggestions\":[]}\n\n"
            "Rules:\n"
            "- Do NOT diagnose.\n"
            "- Keep output simple.\n"
            "- Focus on trends across multiple members.\n"
            "- Return valid JSON only.\n\n"
            f"Family health data:\n{json.dumps(payload_data)}"
        )
    
    def analyze_prescription_text(self, text):
        provider = current_app.config["AI_PROVIDER"].strip().lower()
        if provider != "gemini":
            raise AppError("AI enhancement not configured", 503)

        api_key = current_app.config["GEMINI_API_KEY"].strip()
        if not api_key:
            raise AppError("AI enhancement not configured", 503)

        request_payload = {
            "contents": [
                {
                    "parts": [
                        {"text": self._build_prescription_text_prompt(text)},
                    ]
                }
            ],
            "generationConfig": {
                "responseMimeType": "application/json",
            },
        }

        payload = self._post_json_request(request_payload, api_key)
        return self._parse_response(payload)

    @staticmethod
    def _build_prescription_text_prompt(text):
        return (
            "You are analyzing a medical prescription.\n\n"
            "Extract and return JSON:\n"
            "{\"summary\":\"\",\"medicines\":[{\"form\":\"\",\"medicine_name\":\"\",\"strength\":\"\","
            "\"frequency\":\"\",\"duration\":\"\",\"confidence_score\":0.0,\"source_line\":\"\"}],\"doctor_name\":\"\",\"disease\":\"\","
            "\"tests_recommended\":[],\"risks\":[],\"precautions\":[]}\n\n"
            "Rules:\n"
            "- Do NOT diagnose.\n"
            "- Keep language simple.\n"
            "- Extract only medicines or prescribed treatment products.\n"
            "- Do not include instruction-only lines as medicines.\n"
            "- If uncertain, return lower confidence instead of inventing medicine names.\n"
            "- Return valid JSON only.\n\n"
            f"Prescription OCR text:\n{text[:12000]}"
        )
