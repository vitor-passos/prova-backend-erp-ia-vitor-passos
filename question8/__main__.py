import json
import sys

from .app.agente import responder


def main() -> None:
    if len(sys.argv) > 1:
        pergunta = " ".join(sys.argv[1:]).strip()
    else:
        pergunta = sys.stdin.read().strip()
    if not pergunta:
        print("informe uma pergunta", file=sys.stderr)
        raise SystemExit(1)
    json.dump(responder(pergunta), sys.stdout, ensure_ascii=False, indent=2)
    sys.stdout.write("\n")


if __name__ == "__main__":
    main()
