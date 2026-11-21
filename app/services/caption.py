import json
from string import Template

from app.prompts import format_brand, load_text, load_yaml
from app.providers.gemini import generate_text


def to_json(data: dict) -> str:
    return json.dumps(data, ensure_ascii=False, indent=2)


def format_examples(fewshot: dict) -> str:
    blocks = []
    for i, ex in enumerate(fewshot["examples"], start=1):
        blocks.append(
            f'<contoh nomor="{i}" tipe="{ex["type"]}">\n'
            f"<event>\n{to_json(ex['input'])}\n</event>\n"
            f"<output>\n{to_json(ex['output'])}\n</output>\n"
            f"</contoh>"
        )
    return "\n\n".join(blocks)


def build_caption_prompt(event: dict) -> str:
    template = Template(load_text("caption_v1.txt"))
    return template.substitute(
        brand_profile=format_brand(load_yaml("brand_profile_v1.yaml")),
        examples=format_examples(load_yaml("caption_fewshot_v1.yaml")),
        event=to_json(event),
    )


async def generate_caption(event: dict) -> str:
    prompt = build_caption_prompt(event)
    return await generate_text(prompt)
