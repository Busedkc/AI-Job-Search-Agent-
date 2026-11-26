"""CV okuma. Kişisel resume.md yoksa örnek dosyaya düşer."""
from shared.config import DATA_DIR


def load_resume() -> str:
    path = DATA_DIR / "resume.md"
    if not path.exists():
        path = DATA_DIR / "resume.example.md"
    return path.read_text(encoding="utf-8")


def _parse_list(resume: str, key: str) -> list[str]:
    """CV'deki "<key>:" satırını virgülle böler. LLM gerektirmez."""
    for line in resume.splitlines():
        if key in line.lower():
            items = line.split(":", 1)[1].replace("**", "")
            return [r.strip() for r in items.split(",") if r.strip()]
    return []


def parse_target_roles(resume: str) -> list[str]:
    return _parse_list(resume, "target roles")


def parse_avoid_roles(resume: str) -> list[str]:
    return _parse_list(resume, "avoid:")


if __name__ == "__main__":  # /ilan-tara skill'i rolleri buradan alır
    print(parse_target_roles(load_resume()))