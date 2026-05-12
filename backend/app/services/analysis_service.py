import re


class AnalysisService:
    form_patterns = {
        "tablet": r"\b(?:tab|tabs|tablet|tablets)\b",
        "capsule": r"\b(?:cap|caps|capsule|capsules)\b",
        "syrup": r"\b(?:syr|syrup)\b",
        "injection": r"\b(?:inj|injection)\b",
        "drops": r"\b(?:drop|drops)\b",
        "cream": r"\b(?:cream|crm)\b",
        "gel": r"\b(?:gel)\b",
        "lotion": r"\b(?:lotion)\b",
        "serum": r"\b(?:serum)\b",
        "ointment": r"\b(?:ointment|oint)\b",
        "cleanser": r"\b(?:cleanser|face wash|wash)\b",
        "sunscreen": r"\b(?:sunscreen|spf)\b",
    }
    strength_pattern = re.compile(r"\b\d+(?:\.\d+)?\s*(?:mg|mcg|ml|iu)\b", re.IGNORECASE)
    frequency_patterns = (
        r"\bOD\b",
        r"\bBD\b",
        r"\bTDS\b",
        r"\bHS\b",
        r"\bSOS\b",
        r"\bonce daily\b",
        r"\btwice daily\b",
        r"\bthrice daily\b",
        r"\bonce a day\b",
        r"\btwice a day\b",
        r"\bevery\s+\d+\s*(?:hour|hours|hourly)\b",
        r"\b\d-\d-\d\b",
        r"\bmorning\b",
        r"\bnight\b",
    )
    duration_pattern = re.compile(
        r"\b(?:for\s+)?\d+\s*(?:day|days|week|weeks|month|months)\b",
        re.IGNORECASE,
    )
    risk_keywords = {
        "allergy": "Possible allergy concern mentioned.",
        "diabetes": "Diabetes-related care may need close monitoring.",
        "hypertension": "Blood pressure history may require continued monitoring.",
        "pregnant": "Pregnancy-related caution may apply.",
        "kidney": "Kidney-related medicine dosing may need review.",
        "liver": "Liver-related medicine dosing may need review.",
        "asthma": "Respiratory history may need monitoring.",
    }
    precaution_keywords = {
        "after food": "Follow meal timing instructions carefully.",
        "before food": "Take medicine at the prescribed time before meals.",
        "water": "Maintain hydration as directed.",
        "rest": "Follow advised rest and recovery guidance.",
        "avoid": "Review any avoidance instructions in the report.",
    }
    instruction_tokens = {
        "a", "an", "and", "at", "apply", "before", "consultation", "daily", "day", "days",
        "diagnosis", "doctor", "every", "face", "followup", "for", "hour", "hourly", "hours",
        "in", "instructions", "liberally", "morning", "neck", "night", "notes", "of", "on",
        "only", "pea", "prescription", "repeat", "review", "sized", "step", "the", "to",
        "twice", "valid", "visit", "wice", "with", "wl", "ys",
    }
    blocked_name_patterns = (
        r"\bconsultation\b",
        r"\bfollowup\b",
        r"\breview\b",
        r"\bapply\b",
        r"\bliberally\b",
        r"\brepeat\b",
        r"\bevery\s+\d*\s*(?:hour|hours|hourly)\b",
        r"\btwice\s+a\s+day\b",
        r"\bonce\s+a\s+day\b",
        r"\bfor\s+\d+\s*(?:day|days|week|weeks|month|months)\b",
    )
    generic_product_terms = {"cream", "gel", "lotion", "serum", "ointment", "sunscreen", "cleanser"}
    lab_markers = (
        "hemoglobin",
        "wbc",
        "rbc",
        "platelet",
        "cholesterol",
        "glucose",
        "creatinine",
        "bilirubin",
        "thyroid",
        "triglycerides",
        "reference range",
        "normal range",
    )

    def analyze_text(self, extracted_text):
        normalized_text = self.normalize_ocr_text(extracted_text or "")
        if not normalized_text:
            return {
                "summary": "No analysis available.",
                "medicines_detected": [],
                "dosage_lines": [],
                "possible_risks": [],
                "precautions": [],
            }

        lines = [line.strip() for line in normalized_text.splitlines() if line.strip()]
        medicines = self._filter_medicine_candidates(self._extract_medicines(lines))
        dosage_lines = self._extract_dosage_lines(lines)
        possible_risks = self._find_risks(normalized_text)
        precautions = self._find_precautions(normalized_text, dosage_lines)

        summary_parts = []
        if medicines:
            summary_parts.append(f"Detected {len(medicines)} medicine candidate(s).")
        if dosage_lines:
            summary_parts.append(f"Detected {len(dosage_lines)} dosage instruction line(s).")
        if possible_risks:
            summary_parts.append("Potential risks or conditions were flagged for review.")
        if not summary_parts:
            summary_parts.append("Text was extracted, but prescription confidence is limited.")

        return {
            "summary": " ".join(summary_parts),
            "medicines_detected": medicines,
            "dosage_lines": dosage_lines,
            "possible_risks": possible_risks,
            "precautions": precautions,
        }

    def normalize_ocr_text(self, text):
        normalized_lines = []

        for raw_line in text.splitlines():
            line = raw_line.strip()
            if not line:
                continue

            line = re.sub(r"[|_`~]+", " ", line)
            line = re.sub(r"[^\w\s/().,+-]", " ", line)
            line = re.sub(r"\b0D\b", "OD", line, flags=re.IGNORECASE)
            line = re.sub(r"\b8D\b", "BD", line, flags=re.IGNORECASE)
            line = re.sub(r"\bT0S\b", "TDS", line, flags=re.IGNORECASE)
            line = re.sub(r"\b5OS\b", "SOS", line, flags=re.IGNORECASE)
            line = re.sub(r"(?<=\d)\s+(?=(?:mg|mcg|ml|iu)\b)", "", line, flags=re.IGNORECASE)
            line = " ".join(self._normalize_token(token) for token in line.split())
            line = re.sub(r"\b1x\b", "1x", line, flags=re.IGNORECASE)
            line = re.sub(r"\s+", " ", line).strip(" .,-")

            if line:
                normalized_lines.append(line)

        return "\n".join(normalized_lines)

    def analyze_lab_report(self, extracted_text):
        normalized_text = self.normalize_ocr_text(extracted_text or "")
        if not normalized_text:
            return {
                "summary": "No analysis available.",
                "medicines_detected": [],
                "dosage_lines": [],
                "possible_risks": [],
                "precautions": [],
            }

        lines = [line.strip() for line in normalized_text.splitlines() if line.strip()]
        abnormalities = self._extract_lab_abnormalities(lines)
        recommendations = self._build_lab_recommendations(normalized_text, abnormalities)

        if abnormalities:
            summary = (
                f"Detected {len(abnormalities)} lab finding(s) that may need review. "
                "Please review the highlighted values with a clinician."
            )
        elif self._looks_like_lab_report(normalized_text):
            summary = "Lab report text was extracted. No clear abnormal findings were confidently identified."
        else:
            summary = "Text was extracted, but the lab report explanation is limited."

        return {
            "summary": summary,
            "medicines_detected": [],
            "dosage_lines": [],
            "possible_risks": abnormalities,
            "precautions": recommendations,
        }

    def _extract_medicines(self, lines):
        candidates = []

        for line in lines:
            candidate = self._parse_medicine_line(line)
            if candidate:
                candidates.append(candidate)

        return candidates

    def _parse_medicine_line(self, line):
        lowered = line.lower()

        form = self._find_form(lowered)
        strength = self._find_strength(line)
        frequency = self._find_frequency(line)
        duration = self._find_duration(line)
        medicine_name = self._extract_medicine_name(line, form, strength, frequency, duration)

        score = 0.2
        if form:
            score += 0.28
        if strength:
            score += 0.22
        if frequency:
            score += 0.2
        if duration:
            score += 0.1
        if medicine_name:
            score += 0.15
        if len(line.split()) >= 2:
            score += 0.05

        if not (form or strength or frequency or duration):
            return None

        if score < 0.35 and not (form or strength or frequency):
            return None

        return {
            "form": form or "unknown",
            "medicine_name": medicine_name or self._fallback_name(line),
            "strength": strength,
            "frequency": frequency,
            "duration": duration,
            "confidence_score": round(min(score, 0.99), 2),
            "source_line": line,
        }

    def _extract_dosage_lines(self, lines):
        results = []

        for line in lines:
            if self._find_frequency(line) or self._find_duration(line):
                if line not in results:
                    results.append(line)

        return results

    def _find_form(self, lowered_line):
        for form, pattern in self.form_patterns.items():
            if re.search(pattern, lowered_line, re.IGNORECASE):
                return form
        return None

    def _find_strength(self, line):
        match = self.strength_pattern.search(line)
        return match.group(0) if match else None

    def _find_frequency(self, line):
        for pattern in self.frequency_patterns:
            match = re.search(pattern, line, re.IGNORECASE)
            if match:
                return match.group(0).upper() if match.group(0).isalpha() else match.group(0)
        return None

    def _find_duration(self, line):
        match = self.duration_pattern.search(line)
        return match.group(0) if match else None

    def _extract_medicine_name(self, line, form, strength, frequency, duration):
        cleaned = line
        cleaned = self._truncate_instruction_tail(cleaned)

        if form:
            cleaned = re.sub(self.form_patterns[form], " ", cleaned, flags=re.IGNORECASE)
        if strength:
            cleaned = cleaned.replace(strength, " ")
        if frequency:
            cleaned = re.sub(re.escape(frequency), " ", cleaned, flags=re.IGNORECASE)
        if duration:
            cleaned = re.sub(re.escape(duration), " ", cleaned, flags=re.IGNORECASE)

        cleaned = re.sub(
            r"\b(?:take|apply|use|for|after food|before food|morning|night|daily|at|repeat|every|consultation|review|visit|step)\b",
            " ",
            cleaned,
            flags=re.IGNORECASE,
        )
        cleaned = re.sub(r"\([^)]*\)", " ", cleaned)
        cleaned = re.sub(r"\b\d-\d-\d\b", " ", cleaned)
        cleaned = re.sub(r"\s+", " ", cleaned).strip(" .,-")

        tokens = cleaned.split()
        probable_tokens = [token for token in tokens if self._looks_like_name_token(token)]

        if probable_tokens:
            return " ".join(probable_tokens[:4])

        return None

    def _looks_like_name_token(self, token):
        lowered = token.lower()
        if lowered in {"od", "bd", "tds", "hs", "sos"}:
            return False
        if lowered in self.instruction_tokens:
            return False
        if re.fullmatch(r"\d+(?:\.\d+)?", token):
            return False
        if re.search(r"(mg|mcg|ml|iu)$", lowered):
            return False
        return len(token) > 1

    def _fallback_name(self, line):
        parts = line.split()
        return " ".join(parts[:4]) if parts else "Uncertain medicine candidate"

    def _normalize_token(self, token):
        strength_match = re.fullmatch(r"([0-9OlI]+)(mg|mcg|ml|iu)", token, re.IGNORECASE)
        if strength_match:
            numeric_part = strength_match.group(1).replace("O", "0").replace("o", "0")
            numeric_part = numeric_part.replace("I", "1").replace("l", "1")
            return f"{numeric_part}{strength_match.group(2)}"

        if re.search(r"[A-Za-z]", token) and re.search(r"\d", token):
            token = token.replace("0", "O")
            if not re.search(r"^\d", token):
                token = token.replace("1", "l")
        return token

    def _filter_medicine_candidates(self, candidates):
        filtered = []
        seen_names = set()

        for candidate in candidates:
            normalized_name = self._normalize_candidate_name(candidate.get("medicine_name"))
            if not normalized_name:
                continue

            normalized_name = self._enrich_candidate_name(normalized_name, candidate.get("form"))

            if self._is_instruction_like_name(normalized_name):
                continue

            candidate = {
                **candidate,
                "medicine_name": normalized_name,
            }

            dedupe_key = re.sub(r"[^a-z0-9]+", " ", normalized_name.lower()).strip()
            if dedupe_key in seen_names:
                continue

            if not self._is_likely_medicine_candidate(candidate):
                continue

            seen_names.add(dedupe_key)
            filtered.append(candidate)

        return filtered

    def filter_medicine_candidates(self, candidates):
        return self._filter_medicine_candidates(candidates or [])

    def _normalize_candidate_name(self, name):
        cleaned = re.sub(r"\([^)]*\)", " ", (name or ""))
        cleaned = self._truncate_instruction_tail(cleaned)
        cleaned = re.sub(r"[^A-Za-z0-9+\- ]", " ", cleaned)
        cleaned = re.sub(r"\s+", " ", cleaned).strip(" .,-")
        if not cleaned:
            return ""

        tokens = [token for token in cleaned.split() if self._looks_like_name_token(token)]
        if not tokens:
            return ""

        return " ".join(tokens[:6])

    def _is_instruction_like_name(self, name):
        lowered = name.lower()
        return any(re.search(pattern, lowered, re.IGNORECASE) for pattern in self.blocked_name_patterns)

    def _is_likely_medicine_candidate(self, candidate):
        name = candidate.get("medicine_name") or ""
        tokens = name.split()
        meaningful_tokens = [
            token for token in tokens
            if len(token) > 2 and token.lower() not in self.instruction_tokens and not token.isdigit()
        ]

        if not meaningful_tokens:
            return False

        if len(meaningful_tokens) == 1 and meaningful_tokens[0].lower() in self.generic_product_terms:
            return False

        if candidate.get("form") not in {None, "", "unknown"} or candidate.get("strength"):
            return True

        confidence = float(candidate.get("confidence_score") or 0)
        return len(meaningful_tokens) >= 2 and confidence >= 0.6

    def _truncate_instruction_tail(self, text):
        earliest_index = None
        patterns = [
            r"\btwice\s+a\s+day\b",
            r"\bonce\s+a\s+day\b",
            r"\bonce\s+daily\b",
            r"\btwice\s+daily\b",
            r"\bthrice\s+daily\b",
            r"\bevery\s+\d*\s*(?:hour|hours|hourly)\b",
            r"\bapply\b",
            r"\brepeat\b",
            r"\bconsultation\b",
            r"\bfollowup\b",
            r"\breview\b",
            r"\bfor\s+\d+\s*(?:day|days|week|weeks|month|months)\b",
        ]

        for pattern in patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                if earliest_index is None or match.start() < earliest_index:
                    earliest_index = match.start()

        if earliest_index is None:
            return text

        return text[:earliest_index]

    def _enrich_candidate_name(self, name, form):
        tokens = name.split()

        while tokens and len(tokens[-1]) <= 3 and tokens[-1].lower() not in {"spf"}:
            tokens.pop()

        enriched_name = " ".join(tokens).strip()
        if not enriched_name:
            return ""

        normalized_form = (form or "").strip().lower()
        if normalized_form and normalized_form != "unknown":
            if normalized_form not in enriched_name.lower().split() and len(tokens) <= 2:
                enriched_name = f"{enriched_name} {normalized_form.title()}"

        return enriched_name

    def _extract_lab_abnormalities(self, lines):
        results = []

        for line in lines:
            lowered = line.lower()
            if any(marker in lowered for marker in ("high", "low", "abnormal", "positive", "reactive", "critical")):
                results.append(line)
                continue

            if re.search(r"\b[HL]\b", line):
                results.append(line)

        return self._dedupe_preserve_order(results[:10])

    def _build_lab_recommendations(self, text, abnormalities):
        recommendations = []
        lowered = text.lower()

        if abnormalities:
            recommendations.append("Review the abnormal values with the treating doctor.")
        if "fasting" in lowered:
            recommendations.append("Verify whether fasting instructions were followed for this test.")
        if any(keyword in lowered for keyword in ("glucose", "sugar", "hba1c")):
            recommendations.append("Track blood sugar trends with your doctor if these values stay outside range.")
        if any(keyword in lowered for keyword in ("cholesterol", "triglycerides", "ldl", "hdl")):
            recommendations.append("Discuss heart-health follow-up if lipid values are outside the stated range.")
        if any(keyword in lowered for keyword in ("creatinine", "urea", "egfr")):
            recommendations.append("Ask whether kidney function follow-up testing is needed.")
        if any(keyword in lowered for keyword in ("hemoglobin", "rbc", "wbc", "platelet")):
            recommendations.append("Consider repeat blood count follow-up if symptoms continue or values remain abnormal.")

        if not recommendations:
            recommendations.append("Review the report alongside the reference ranges and clinician notes.")

        return self._dedupe_preserve_order(recommendations)

    def _looks_like_lab_report(self, text):
        lowered = text.lower()
        return any(marker in lowered for marker in self.lab_markers)

    @staticmethod
    def _dedupe_preserve_order(items):
        results = []
        for item in items:
            if item and item not in results:
                results.append(item)
        return results

    def _find_risks(self, text):
        lowered = text.lower()
        results = []

        for keyword, message in self.risk_keywords.items():
            if keyword in lowered and message not in results:
                results.append(message)

        return results

    def _find_precautions(self, text, dosage_lines):
        lowered = text.lower()
        results = []

        for keyword, message in self.precaution_keywords.items():
            if keyword in lowered and message not in results:
                results.append(message)

        if dosage_lines and "Follow the prescribed dosage schedule exactly." not in results:
            results.append("Follow the prescribed dosage schedule exactly.")

        return results
