from pathlib import Path

from docx2pdf import convert
from docxtpl import DocxTemplate

from config import BASE_DIR
from schemas import OptimizedResume


TEMPLATE_PATH = BASE_DIR / "templates" / "resume_template.docx"
OUTPUT_ROOT = BASE_DIR / "generated" / "resumes"


class ResumeRenderError(RuntimeError):
    pass


def _context(
    optimized_resume: OptimizedResume,
) -> dict:
    return optimized_resume.model_dump()


def render_resume_docx(
    resume_id: int,
    job_description_id: int,
    optimized_resume: OptimizedResume,
) -> Path:
    if not TEMPLATE_PATH.exists():
        raise ResumeRenderError(f"Resume template not found: {TEMPLATE_PATH}")

    output_directory = OUTPUT_ROOT / f"{resume_id}_{job_description_id}"
    output_directory.mkdir(parents=True, exist_ok=True)

    docx_path = output_directory / "optimized_resume.docx"
    try:
        template = DocxTemplate(str(TEMPLATE_PATH))
        template.render(_context(optimized_resume))
        template.save(str(docx_path))
    except ResumeRenderError:
        raise
    except Exception as exc:
        raise ResumeRenderError(f"Resume rendering failed: {exc}") from exc

    return docx_path


def render_resume_pdf(
    resume_id: int,
    job_description_id: int,
    optimized_resume: OptimizedResume,
) -> Path:
    docx_path = render_resume_docx(
        resume_id=resume_id,
        job_description_id=job_description_id,
        optimized_resume=optimized_resume,
    )
    output_directory = docx_path.parent
    pdf_path = output_directory / "optimized_resume.pdf"

    try:
        convert(str(docx_path), str(pdf_path))
    except Exception as exc:
        raise ResumeRenderError(
            "DOCX to PDF conversion failed. Microsoft Word must be installed "
            "and available on this Windows machine."
        ) from exc

    if not pdf_path.exists() or pdf_path.stat().st_size == 0:
        raise ResumeRenderError("docx2pdf did not create a PDF file.")

    return pdf_path
