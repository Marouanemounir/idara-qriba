"""Start the Telegram demo. Stop with Ctrl+C."""
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))


def main() -> int:
    from idara import telegram
    missing = [k for k in ("TELEGRAM_TOKEN", "GROQ_API_KEY") if not os.getenv(k)]
    if missing:
        print(f"Il manque dans .env : {', '.join(missing)}")
        return 1
    try:
        telegram.run()
    except KeyboardInterrupt:
        return 0
    except telegram.Refused as e:
        print(f"Telegram refuse le jeton ({e}). Vérifiez TELEGRAM_TOKEN.")
    except telegram.httpx.HTTPError as e:
        print(f"Telegram ne répond pas ({type(e).__name__}). Vérifiez la connexion.")
    return 1


if __name__ == "__main__":
    sys.exit(main())
