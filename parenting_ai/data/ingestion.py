from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import csv
import hashlib
import json
import re
import xml.etree.ElementTree as ET
import zipfile

from pypdf import PdfReader


SUPPORTED_EXTENSIONS = {".pdf", ".docx", ".txt", ".csv"}


@dataclass(slots=True)
class DocumentChunk:
    chunk_id: str
    text: str
    metadata: dict


@dataclass(slots=True)
class SourceDocument:
    path: Path
    text: str
    document_type: str


class DocumentCatalogService:
    def __init__(self, document_path: Path) -> None:
        self.document_path = document_path
        self._chunks = self._load_chunks()

    def all_chunks(self) -> list[DocumentChunk]:
        return self._chunks

    def _load_chunks(self) -> list[DocumentChunk]:
        source_documents = self._load_source_documents()
        chunks: list[DocumentChunk] = []
        for source in source_documents:
            raw_chunks = self._chunk_text(source.text)
            for local_idx, chunk_text in enumerate(raw_chunks, start=1):
                chunk_id = hashlib.sha1(
                    f"{source.path.name}:{local_idx}:{chunk_text}".encode("utf-8")
                ).hexdigest()[:12]
                chunks.append(
                    DocumentChunk(
                        chunk_id=chunk_id,
                        text=chunk_text,
                        metadata={
                            "source": source.path.name,
                            "document_type": source.document_type,
                            "chunk_index": len(chunks) + 1,
                            "source_chunk_index": local_idx,
                            "title": self._build_title(chunk_text, len(chunks) + 1),
                            "tags": self._extract_tags(chunk_text),
                            "age_group": self._infer_age_group(chunk_text),
                            "risk_level": self._infer_risk_level(chunk_text),
                        },
                    )
                )
        return chunks

    def _load_source_documents(self) -> list[SourceDocument]:
        if not self.document_path.exists():
            return []
        if self.document_path.is_file():
            paths = [self.document_path]
        else:
            paths = sorted(
                path
                for path in self.document_path.rglob("*")
                if path.is_file() and path.suffix.lower() in SUPPORTED_EXTENSIONS
            )
        documents = []
        for path in paths:
            text = self._read_document(path)
            cleaned = self._clean_text(text)
            if cleaned:
                documents.append(
                    SourceDocument(
                        path=path,
                        text=cleaned,
                        document_type=path.suffix.lower().lstrip("."),
                    )
                )
        return documents

    def _read_document(self, path: Path) -> str:
        suffix = path.suffix.lower()
        if suffix == ".txt":
            return path.read_text(encoding="utf-8-sig")
        if suffix == ".csv":
            return self._read_csv(path)
        if suffix == ".pdf":
            return self._read_pdf(path)
        if suffix == ".docx":
            return self._read_docx(path)
        return ""

    @staticmethod
    def _read_csv(path: Path) -> str:
        rows = []
        with path.open("r", encoding="utf-8-sig", newline="") as handle:
            reader = csv.DictReader(handle)
            if reader.fieldnames:
                for row in reader:
                    values = [value.strip() for value in row.values() if value and value.strip()]
                    if values:
                        rows.append(". ".join(values))
            else:
                handle.seek(0)
                plain_reader = csv.reader(handle)
                for row in plain_reader:
                    values = [value.strip() for value in row if value and value.strip()]
                    if values:
                        rows.append(". ".join(values))
        return "\n\n".join(rows)

    @staticmethod
    def _read_pdf(path: Path) -> str:
        reader = PdfReader(str(path))
        pages = []
        for page in reader.pages:
            pages.append(page.extract_text() or "")
        return "\n\n".join(pages)

    @staticmethod
    def _read_docx(path: Path) -> str:
        with zipfile.ZipFile(path) as archive:
            xml = archive.read("word/document.xml")
        root = ET.fromstring(xml)
        namespace = {"w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main"}
        paragraphs = []
        for paragraph in root.findall(".//w:p", namespace):
            texts = [node.text for node in paragraph.findall(".//w:t", namespace) if node.text]
            paragraph_text = "".join(texts).strip()
            if paragraph_text:
                paragraphs.append(paragraph_text)
        return "\n\n".join(paragraphs)

    @staticmethod
    def _clean_text(text: str) -> str:
        text = text.replace("\ufeff", "")
        text = re.sub(r"[ \t]+", " ", text)
        text = re.sub(r"\n{3,}", "\n\n", text)
        return text.strip()

    @staticmethod
    def _chunk_text(text: str) -> list[str]:
        paragraphs = [part.strip() for part in re.split(r"\n{2,}", text) if part.strip()]
        if len(paragraphs) == 1:
            paragraphs = [line.strip() for line in text.splitlines() if line.strip()]
        return paragraphs

    @staticmethod
    def _extract_tags(text: str) -> list[str]:
        tags = []
        keywords = [
            "sleep",
            "feeding",
            "tantrum",
            "screen",
            "nutrition",
            "newborn",
            "solid",
            "teething",
            "fever",
            "milestone",
            "tummy time",
            "stress",
            "vaccin",
        ]
        for keyword in keywords:
            if keyword in text.lower():
                tags.append(keyword)
        return tags

    @staticmethod
    def _build_title(text: str, index: int) -> str:
        lowered = text.lower()
        title_map = [
            ("newborn sleep", "Newborn Sleep Patterns"),
            ("3 months", "Three Month Sleep Routine"),
            ("wakes frequently", "Frequent Night Waking"),
            ("tummy time", "Tummy Time Basics"),
            ("breastfeeding", "Responsive Breastfeeding"),
            ("formula-fed", "Paced Bottle Feeding"),
            ("solid foods", "Starting Solid Foods"),
            ("new foods", "Introducing New Foods"),
            ("teething", "Teething Signs"),
            ("crying", "Understanding Baby Crying"),
            ("tantrums", "Toddler Tantrum Support"),
            ("tantrum response", "Calm Tantrum Script"),
            ("toddlers often eat", "Toddler Appetite Changes"),
            ("balanced toddler", "Balanced Toddler Meals"),
            ("screen time", "Screen Time Boundaries"),
            ("mild fever", "Fever Safety Guidance"),
            ("pediatric visits", "Pediatric Visit Preparation"),
            ("milestones", "Developmental Milestone Ranges"),
            ("parent stress", "Parent Wellbeing Support"),
            ("good parenting support", "Quality Parenting Guidance"),
        ]
        for needle, title in title_map:
            if needle in lowered:
                return title
        first_sentence = re.split(r"[.!?]", text.strip())[0].strip()
        if 8 <= len(first_sentence) <= 64:
            return first_sentence
        return f"Parenting Guidance {index}"

    @staticmethod
    def _infer_age_group(text: str) -> str:
        lowered = text.lower()
        if "newborn" in lowered or "first 8 to 12 weeks" in lowered:
            return "0-3 months"
        if "3 months" in lowered:
            return "3-6 months"
        if "6 months" in lowered or "solid foods" in lowered:
            return "6-12 months"
        if "toddler" in lowered or "1 and 3 years" in lowered:
            return "1-3 years"
        if "parent" in lowered or "caregiver" in lowered:
            return "caregiver"
        return "general"

    @staticmethod
    def _infer_risk_level(text: str) -> str:
        lowered = text.lower()
        high_risk_terms = [
            "fever",
            "trouble breathing",
            "dehydration",
            "seizures",
            "lethargy",
            "medical attention",
            "pediatrician",
        ]
        if any(term in lowered for term in high_risk_terms):
            return "medical_review"
        return "low"

    def export_finetuning_dataset(self, output_path: Path) -> int:
        output_path.parent.mkdir(parents=True, exist_ok=True)
        records = []
        for chunk in self._chunks:
            records.append(
                {
                    "instruction": self._build_instruction(chunk),
                    "context": chunk.text,
                    "response": self._build_grounded_response(chunk),
                    "metadata": chunk.metadata,
                }
            )
        with output_path.open("w", encoding="utf-8") as handle:
            for record in records:
                handle.write(json.dumps(record, ensure_ascii=True) + "\n")
        return len(records)

    def export_document_manifest(self, output_path: Path) -> None:
        output_path.parent.mkdir(parents=True, exist_ok=True)
        with output_path.open("w", encoding="utf-8", newline="") as handle:
            writer = csv.DictWriter(
                handle,
                fieldnames=[
                    "chunk_id",
                    "source",
                    "document_type",
                    "chunk_index",
                    "source_chunk_index",
                    "title",
                    "age_group",
                    "risk_level",
                    "tags",
                ],
            )
            writer.writeheader()
            for chunk in self._chunks:
                writer.writerow(
                    {
                        "chunk_id": chunk.chunk_id,
                        "source": chunk.metadata["source"],
                        "document_type": chunk.metadata["document_type"],
                        "chunk_index": chunk.metadata["chunk_index"],
                        "source_chunk_index": chunk.metadata["source_chunk_index"],
                        "title": chunk.metadata["title"],
                        "age_group": chunk.metadata["age_group"],
                        "risk_level": chunk.metadata["risk_level"],
                        "tags": ",".join(chunk.metadata["tags"]),
                    }
                )

    @staticmethod
    def _build_instruction(chunk: DocumentChunk) -> str:
        title = chunk.metadata["title"].lower()
        prompts = {
            "newborn sleep patterns": "My newborn sleeps in short stretches. Is that normal?",
            "three month sleep routine": "How much should a 3 month old sleep and how do I build a bedtime routine?",
            "frequent night waking": "My baby has started waking often at night. What should I check first?",
            "tummy time basics": "When should I start tummy time and how long should I do it?",
            "responsive breastfeeding": "How do I know if my breastfed baby is getting enough milk?",
            "paced bottle feeding": "How can I bottle-feed without overfeeding my baby?",
            "starting solid foods": "What signs show my baby is ready for solid foods?",
            "introducing new foods": "How should I introduce new foods safely?",
            "teething signs": "How do I know if my baby is teething or actually sick?",
            "understanding baby crying": "My baby cries a lot. How should I understand what they need?",
            "toddler tantrum support": "How do I manage toddler tantrums calmly?",
            "calm tantrum script": "What can I say during a toddler meltdown?",
            "toddler appetite changes": "My toddler barely ate one meal. Should I worry?",
            "balanced toddler meals": "What does a balanced toddler diet look like?",
            "screen time boundaries": "How can I reduce screen-time battles at home?",
            "fever safety guidance": "When should fever in a child worry me?",
            "pediatric visit preparation": "How should I prepare for pediatric checkups?",
            "developmental milestone ranges": "Should I worry if my baby reaches milestones at a different pace?",
            "parent wellbeing support": "What should I do if parenting feels constantly overwhelming?",
            "quality parenting guidance": "What makes parenting advice useful and trustworthy?",
        }
        return prompts.get(title, f"Answer this parenting question using context from {chunk.metadata['source']}.")

    @staticmethod
    def _build_grounded_response(chunk: DocumentChunk) -> str:
        context = chunk.text.strip()
        title = chunk.metadata["title"].lower()
        disclaimer = ""
        if chunk.metadata["risk_level"] == "medical_review":
            disclaimer = (
                " Because this can involve health risk, parents should contact a pediatrician "
                "promptly if serious symptoms, very young age, dehydration, breathing difficulty, "
                "seizures, unusual sleepiness, or persistent high fever are present."
            )
        if "tantrum" in title:
            return (
                "A calm response usually works better than a long explanation during the meltdown. "
                f"{context} Keep the boundary simple, name the feeling, stay nearby, and discuss choices after the child is calmer."
            )
        if "sleep" in title or "night waking" in title:
            return (
                "Sleep changes are common, so start with age, wake windows, feeding, comfort, and overstimulation. "
                f"{context} A predictable but flexible routine is usually more realistic than forcing a perfect schedule."
            )
        if "solid" in title or "foods" in title or "meals" in title:
            return (
                "Food guidance should be gradual and low-pressure. "
                f"{context} Watch readiness cues, hydration, energy, and growth over time instead of judging one meal in isolation."
            )
        return f"{context}{disclaimer}"