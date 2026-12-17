#!/usr/bin/env python3
"""Interactive insurance knowledge chatbot.

Run with:
    python3 insurance.py

Optional source files (PDF, DOCX, or TXT) can be supplied:
    python3 insurance.py path/to/insurance.pdf
"""

import argparse
import re
import sys
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Iterable


INSURANCE_KNOWLEDGE = {
    "life insurance": (
        "Life insurance provides financial support to beneficiaries after the insured "
        "person dies. Term life insurance provides coverage for a fixed period, while "
        "whole life and endowment policies combine coverage with a savings or investment "
        "component. A policy can cover debts, dependents, education costs, funeral costs "
        "and future household expenses."
    ),
    "term life insurance": (
        "Term life insurance provides cover for a selected period, such as 10, 20 or 30 "
        "years. It usually offers a high sum assured at a lower premium than permanent "
        "life insurance. It generally has no maturity benefit unless the policy has a "
        "separate return-of-premium feature."
    ),
    "health insurance": (
        "Health insurance helps pay eligible medical and hospitalization expenses. "
        "Important details include the sum insured, deductible, copayment, room-rent "
        "limit, exclusions, waiting periods, network hospitals and claim procedures."
    ),
    "motor insurance": (
        "Motor insurance protects a vehicle owner from specified financial losses. "
        "Third-party insurance covers injury or damage caused to other people or property. "
        "Comprehensive insurance generally adds own-damage cover, subject to policy terms "
        "and exclusions."
    ),
    "third party insurance": (
        "Third-party motor insurance covers liability for injury, death or property damage "
        "caused to another person. It does not usually cover damage to the policyholder's "
        "own vehicle."
    ),
    "comprehensive insurance": (
        "Comprehensive motor insurance combines third-party liability with own-damage cover "
        "for risks such as accident, theft, fire and natural events. Add-ons, deductibles, "
        "exclusions and depreciation rules are stated in the policy."
    ),
    "travel insurance": (
        "Travel insurance may cover trip cancellation, medical emergencies, baggage loss, "
        "passport loss and travel delay, depending on the plan. Pre-existing conditions, "
        "high-risk activities and claim deadlines may have restrictions."
    ),
    "insurance premium": (
        "A premium is the amount paid to keep an insurance policy active. It may be paid "
        "monthly, quarterly, half-yearly or annually. Age, coverage, health, vehicle value, "
        "location, deductible and risk factors can affect the premium."
    ),
    "insurance claim": (
        "An insurance claim is a formal request for benefits under a policy. Notify the "
        "insurer promptly, preserve evidence, submit the required documents and follow the "
        "claim procedure. Keep the policy number and claim reference for follow-up."
    ),
    "cashless claim": (
        "A cashless health-insurance claim allows eligible treatment at a network hospital "
        "without paying covered expenses directly. Preauthorization is usually required, "
        "and non-covered items or limits may still be payable by the insured person."
    ),
    "policy cancellation": (
        "Cancellation terms depend on the insurance type and insurer. A refund may be "
        "pro-rata or short-period, and some administrative or paid-risk amounts may be "
        "deducted. Read the policy cancellation clause and compare alternatives before ending cover."
    ),
    "renewal": (
        "Renewal continues an insurance policy for another policy period. Review coverage "
        "limits and exclusions before renewing, pay on time and disclose required changes. "
        "Renewal does not override the policy terms or a waiting-period clause."
    ),
    "waiting period": (
        "A waiting period is the time after a policy starts during which certain conditions "
        "or benefits are not payable. Initial, disease-specific and pre-existing-disease "
        "waiting periods can differ."
    ),
    "deductible": (
        "A deductible is the amount or percentage paid by the insured before the insurer "
        "pays the remaining eligible covered loss, according to the policy. A higher "
        "deductible can reduce the premium but increases out-of-pocket cost."
    ),
    "nominee": (
        "A nominee is the person designated to receive policy proceeds or help complete "
        "the claim process. The actual beneficiary and legal entitlement can vary by policy "
        "law and policy type; keep names and relationships current."
    ),
    "no claim bonus": (
        "A no-claim bonus is a discount or additional benefit granted for a claim-free "
        "period, subject to policy terms. It may be lost or reduced after certain claims "
        "and can differ for motor and health insurance."
    ),
    "documents": (
        "Common insurance documents include the filled proposal form, identity and address "
        "proof, medical reports, nomination details and, for motor insurance, vehicle "
        "registration and driving-license details. Claim documents vary by policy."
    ),
}


FAQ = {
    "what is insurance": "Insurance is a contract that provides financial protection against specified losses in exchange for premiums.",
    "what is a policy": "An insurance policy is the legal contract defining coverage, exclusions, limits, premiums and claim conditions.",
    "what is a sum insured": "The sum insured is the maximum amount the insurer may pay for covered losses under the policy limits.",
    "how to file a claim": "Contact the insurer promptly, report the incident, preserve evidence, collect required documents and submit the claim through the specified channel.",
    "how to choose insurance": "Compare the insured risk, coverage, exclusions, waiting periods, network, claim settlement terms and total cost for your needs.",
    "is insurance tax deductible": "Tax treatment varies by country and policy. A qualified tax adviser or insurer should confirm current rules.",
    "what is a copayment": "A copayment is the fixed percentage or amount of an eligible claim that the insured person pays.",
    "what is exclusion": "An exclusion is a loss or circumstance for which the insurance policy does not provide cover.",
}


GREETING_WORDS = {"hi", "hello", "hey", "good morning", "good afternoon", "good evening"}
THANK_WORDS = {"thanks", "thank you", "thanks a lot", "thankyou"}


def answer_greeting(normalized: str) -> str | None:
    if normalized in GREETING_WORDS:
        return "Hello! I can answer questions about life, health, motor, travel and insurance claims."
    if normalized in THANK_WORDS:
        return "You're welcome! What insurance topic would you like help with?"
    return None


def normalize(text: str) -> str:
    return " ".join(re.findall(r"[a-z0-9]+", text.lower()))


def extract_docx(path: Path) -> str:
    namespace = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
    parts = []
    with zipfile.ZipFile(path) as archive:
        root = ET.fromstring(archive.read("word/document.xml"))
        for paragraph in root.iter(namespace + "p"):
            text = "".join(
                node.text or ""
                for node in paragraph.iter(namespace + "t")
            )
            if text.strip():
                parts.append(text.strip())
    return "\n".join(parts)


def extract_pdf(path: Path) -> str:
    try:
        from pypdf import PdfReader
    except ImportError as exc:
        raise RuntimeError(
            "PDF support is unavailable. Install pypdf with "
            "'python3 -m pip install pypdf', then try again."
        ) from exc

    reader = PdfReader(str(path))
    return "\n".join((page.extract_text() or "") for page in reader.pages)


def load_source(path: Path) -> str:
    if not path.exists():
        raise FileNotFoundError(f"Source file not found: {path}")
    if not path.is_file():
        raise ValueError(f"Source path is not a file: {path}")

    suffix = path.suffix.lower()
    if suffix == ".pdf":
        return extract_pdf(path)
    if suffix == ".docx":
        return extract_docx(path)
    if suffix in {".txt", ".md"}:
        return path.read_text(encoding="utf-8")
    raise ValueError(f"Unsupported source format: {suffix or '(none)'}. Use PDF, DOCX, TXT or MD.")


def extract_source_facts(text: str) -> dict[str, str]:
    """Create a conservative small fact index from source text."""
    facts = {}
    for block in re.split(r"\n{2,}", text):
        lines = [line.strip() for line in block.splitlines() if line.strip()]
        if len(lines) >= 2:
            title = normalize(lines[0])
            if 2 <= len(title) <= 80:
                facts[title] = " ".join(lines[1:])
    return facts


def keywords(text: str) -> set[str]:
    stop_words = {
        "a", "an", "and", "are", "can", "do", "for", "how", "i", "is", "me",
        "of", "the", "to", "what", "when", "where", "which", "with", "why",
    }
    return {word for word in normalize(text).split() if word not in stop_words}


def answer_question(question: str, source_facts: dict[str, str] | None = None) -> str:
    normalized = normalize(question)
    words = keywords(question)

    greeting_answer = answer_greeting(normalized)
    if greeting_answer:
        return greeting_answer

    if normalized in FAQ:
        return FAQ[normalized]

    best_key = None
    best_score = 0

    for key, answer in INSURANCE_KNOWLEDGE.items():
        key_words = set(normalize(key).split())
        score = len(words & key_words)
        if normalize(key) in normalized:
            score += 10
        if score > best_score:
            best_key = key
            best_score = score

    if best_score:
        return INSURANCE_KNOWLEDGE[best_key]

    if source_facts:
        source_words = set(words)
        best_fact = None
        best_fact_score = 0
        for title, fact in source_facts.items():
            title_words = set(title.split())
            score = len(source_words & title_words)
            if score > best_fact_score:
                best_fact = fact
                best_fact_score = score
        if best_fact and best_fact_score:
            return best_fact

    return (
        "I could not find a reliable answer in my insurance knowledge. "
        "Try asking about life, term life, health, motor, third-party, "
        "comprehensive, travel, premium, claim, deductible, renewal or "
        "waiting period."
    )


def print_help(source_name: str) -> None:
    print("\nInsurance Chatbot")
    print(f"Knowledge source: {source_name}")
    print("Ask an insurance question, or use:")
    print("  help  - show this help")
    print("  exit  - quit")
    print("  quit  - quit")


def run_chat(source_name: str = "built-in insurance knowledge",
             source_facts: dict[str, str] | None = None) -> None:
    print_help(source_name)
    while True:
        try:
            question = input("\nYou: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nGoodbye.")
            return

        if not question:
            continue

        command = normalize(question)
        if command in {"exit", "quit", "bye"}:
            print("Chatbot: Goodbye.")
            return
        if command in {"help", "?"}:
            print_help(source_name)
            continue

        print("Chatbot:", answer_question(question, source_facts))


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Run an insurance knowledge chatbot.")
    parser.add_argument(
        "source",
        nargs="?",
        type=Path,
        help="Optional PDF, DOCX, TXT or MD knowledge source",
    )
    parser.add_argument(
        "--test",
        action="store_true",
        help="Run checks instead of starting the interactive chatbot",
    )
    return parser


def run_tests() -> int:
    checks = [
        ("Hi", "hello"),
        ("Good morning", "hello"),
        ("Thank you", "welcome"),
        ("What is term life insurance?", "Term life"),
        ("How do I file a claim?", "claim"),
        ("What is a deductible?", "deductible"),
        ("How can I choose insurance?", "coverage"),
        ("Unknown xyz", "could not find"),
    ]
    for question, expected in checks:
        result = answer_question(question)
        if expected.lower() not in result.lower():
            print(f"FAIL: {question!r}", file=sys.stderr)
            print(f"Expected {expected!r} in: {result}", file=sys.stderr)
            return 1
    print("All chatbot checks passed.")
    return 0


def main(argv: Iterable[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if args.test:
        return run_tests()

    source_facts = None
    source_name = "built-in insurance knowledge"
    if args.source:
        try:
            text = load_source(args.source)
            source_facts = extract_source_facts(text)
            source_name = str(args.source)
        except (OSError, ValueError, RuntimeError) as exc:
            print(f"Error: {exc}", file=sys.stderr)
            return 1

    run_chat(source_name, source_facts)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
