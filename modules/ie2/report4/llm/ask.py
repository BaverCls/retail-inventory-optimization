"""Ask the IE-2 LLM analyst a question from the terminal.

    python ask.py "Which product cost us the most in lost sales?"
    python ask.py            # interactive: type questions, empty line to quit
Needs GEMINI_API_KEY. Prints the generated SQL, the result rows and the answer.
"""
import sys

from analyst import GeminiLLM, ask


def show(rec):
    print("\nSQL:", rec["sql"] or "-")
    if rec["rows"] is not None:
        print("Result:", rec["columns"])
        for r in rec["rows"][:10]:
            print("  ", r)
        if len(rec["rows"]) > 10:
            print(f"   ... {len(rec['rows'])} rows")
    print("\nAnswer:", rec["answer"])
    if rec.get("caveats"):
        print("Caveats:", "; ".join(rec["caveats"]))
    if rec["error"]:
        print("Error:", rec["error"])
    print(f"({rec['model']}, {rec['seconds']} s)\n")


def main():
    llm = GeminiLLM()
    print("Model:", llm.model)
    if len(sys.argv) > 1:
        show(ask(" ".join(sys.argv[1:]), llm))
        return
    while True:
        q = input("Question> ").strip()
        if not q:
            break
        show(ask(q, llm))


if __name__ == "__main__":
    main()
