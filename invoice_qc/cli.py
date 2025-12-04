# invoice_qc/cli.py

import typer
import json
from pathlib import Path

from invoice_qc.extractor import extract_from_dir
from invoice_qc.validator import validate_batch

app = typer.Typer()


@app.command()
def extract(
    pdf_dir: str = typer.Option(..., "--pdf-dir", help="Directory containing PDF files"),
    output: str = typer.Option(..., "--output", help="Where to save extracted JSON output"),
):
    pdf_dir = Path(pdf_dir)
    out = extract_from_dir(str(pdf_dir))

    with open(output, "w", encoding="utf-8") as f:
        json.dump(out, f, indent=2, ensure_ascii=False)

    typer.echo(f"Extracted {len(out)} documents -> {output}")


@app.command()
def validate(
    input: str = typer.Option(..., "--input", help="Extracted JSON file"),
    report: str = typer.Option(..., "--report", help="Validation report filename"),
):
    with open(input, "r", encoding="utf-8") as f:
        docs = json.load(f)

    results = validate_batch(docs)

    with open(report, "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2, ensure_ascii=False)

    typer.echo(f"Written report -> {report}")
    typer.echo(f"Summary -> {results['summary']}")

    if results["summary"]["invalid_documents"] > 0:
        raise typer.Exit(code=2)


@app.command()
def full_run(
    pdf_dir: str = typer.Option(..., "--pdf-dir", help="Directory containing PDF files"),
    report: str = typer.Option(..., "--report", help="Combined report output"),
):
    temp = Path("extracted_temp.json")

    extract(pdf_dir=pdf_dir, output=str(temp))
    validate(input=str(temp), report=report)

    try:
        temp.unlink()
    except:
        pass


if __name__ == "__main__":
    app()
