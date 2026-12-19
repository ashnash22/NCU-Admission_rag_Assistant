
"""
OCR processor with confidence scoring, digit flagging, and graceful degradation.
"""

import shutil
import logging
from pathlib import Path
from typing import Any, Dict, Optional

from PIL import Image

logger = logging.getLogger(__name__)



class OCRProcessor:
    def __init__(
        self,
        tesseract_cmd: Optional[str] = None,
        min_confidence: float = 60.0
    ):
        self.min_confidence = min_confidence
        self.tesseract_cmd = None
        self._is_available = False

        # CASE 1: Caller explicitly provides a Tesseract command.
        # Validate ONLY that command. Do not fall back to another path.
        if tesseract_cmd is not None:

            if Path(tesseract_cmd).is_file() or shutil.which(tesseract_cmd):
                self.tesseract_cmd = tesseract_cmd
                self._is_available = True

        # CASE 2: No command provided. Detect automatically.
        else:
            detected = shutil.which("tesseract")

            # Search common Windows installation paths if needed.
            if not detected:
                candidates = [
                    r"C:\Program Files\Tesseract-OCR\tesseract.exe",
                    r"C:\Program Files (x86)\Tesseract-OCR\tesseract.exe",
                ]

                for candidate in candidates:
                    if Path(candidate).is_file():
                        detected = candidate
                        break

            if detected:
                self.tesseract_cmd = detected
                self._is_available = True

        # Configure pytesseract if the executable is available.
        if self._is_available:
            try:
                import pytesseract

                pytesseract.pytesseract.tesseract_cmd = self.tesseract_cmd

            except ImportError:
                logger.warning(
                    "pytesseract Python package is not installed."
                )
                self._is_available = False
                self.tesseract_cmd = None

    


    @property
    def is_available(self) -> bool:
        return self._is_available

    def process_image(self, image: Image.Image) -> Dict[str, Any]:
        """
        Process an image using Tesseract OCR.

        Returns extracted text, average word confidence,
        low-confidence tokens, and ambiguous numeric values.
        """

        # Graceful degradation when OCR is unavailable.
        if not self._is_available:
            return {
                "status": "UNAVAILABLE",
                "text": "",
                "confidence": 0.0,
                "low_confidence_tokens": [],
                "ambiguous_tokens": [],
                "error": "Tesseract OCR binary not found or not in PATH."
            }

        try:
            import pytesseract

            data = pytesseract.image_to_data(
                image,
                output_type=pytesseract.Output.DICT
            )

            confidences = []
            low_conf = []
            ambiguous = []

            n_boxes = len(data["text"])

            for i in range(n_boxes):
                word = data["text"][i].strip()

                if not word:
                    continue

                try:
                    conf = float(data["conf"][i])
                except (ValueError, TypeError):
                    conf = -1.0

                if conf >= 0:
                    confidences.append(conf)

                    if conf < self.min_confidence:
                        low_conf.append({
                            "token": word,
                            "conf": conf,
                            "box": (
                                data["left"][i],
                                data["top"][i],
                                data["width"][i],
                                data["height"][i]
                            )
                        })

                        # Flag uncertain numbers and currency values.
                        if any(
                            char.isdigit() or char in "₹$€%"
                            for char in word
                        ):
                            ambiguous.append({
                                "token": word,
                                "conf": conf,
                                "reason": "low_confidence_numeric"
                            })

            full_text = pytesseract.image_to_string(image)

            avg_conf = (
                sum(confidences) / len(confidences)
                if confidences
                else 0.0
            )

            return {
                "status": "SUCCESS",
                "text": full_text.strip(),
                "confidence": round(avg_conf, 2),
                "low_confidence_tokens": low_conf,
                "ambiguous_tokens": ambiguous,
                "needs_review": (
                    len(ambiguous) > 0
                    or (
                        avg_conf < self.min_confidence
                        and len(confidences) > 0
                    )
                ),
                "error": None
            }

        except Exception as e:
            logger.error("OCR processing failed: %s", e)

            return {
                "status": "ERROR",
                "text": "",
                "confidence": 0.0,
                "low_confidence_tokens": [],
                "ambiguous_tokens": [],
                "error": str(e)
            }
