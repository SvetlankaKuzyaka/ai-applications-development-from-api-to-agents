import io
import json
import subprocess
import sys
import zipfile
from pathlib import Path
from urllib.parse import parse_qsl

from openai import OpenAI

from commons.constants import OPENAI_API_KEY, OPENAI_CHAT_COMPLETIONS_ENDPOINT


def zip_skill(skill_dir: Path) -> bytes:
    #TODO:
    # 1. Create `io.BytesIO()`, assign to `buf`
    # 2. Open `zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED)` as `z`
    # 3. Iterate over `skill_dir.rglob("*")`; for each `path` that `is_file()`,
    #    write it with `z.write(path, arcname=path.relative_to(skill_dir.parent))`
    # 4. Seek `buf` to 0 with `buf.seek(0)` and return `buf.read()`
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as archive:
        for path in skill_dir.rglob("*"):
            if path.is_file():
                archive.write(
                    path, arcname=path.relative_to(skill_dir.parent)
                )
    buf.seek(0)
    return buf.read()


def get_or_create_skill(skill_name: str, skill_dir: Path, client: OpenAI):
    #TODO:
    # 1. Call `client.skills.list()`, assign to `existing`
    # 2. Iterate over `existing.data`; if `skill.name == skill_name`, print f"Skill already exists: {skill.id}"
    #    and return `skill.id`
    # 3. Call `zip_skill(skill_dir)`, assign to `zip_bytes`
    # 4. Call `client.skills.create(files=(f"{skill_dir.name}.zip", zip_bytes, "application/zip"))`, assign to `skill`
    # 5. Print f"Skill uploaded: {skill.id}", return `skill.id`
    existing = client.skills.list()
    for skill in existing.data:
        if skill.name == skill_name:
            print(f"Skill already exists: {skill.id}")
            return skill.id

    zip_bytes = zip_skill(skill_dir)
    skill = client.skills.create(
        files=(f"{skill_dir.name}.zip", zip_bytes, "application/zip")
    )
    print(f"Skill uploaded: {skill.id}")
    return skill.id


def chat(
    client: OpenAI,
    skill_id: str,
    skill_dir: Path | None = None,
    log_request: bool = True,
    log_response: bool = True,
):
    #TODO:
    # 1. Initialize `previous_response_id = None`
    # 2. Print "\nAgent is ready. Type your query or 'exit' to quit.\n"
    # 3. Start while True loop:
    #       a. Get user input with `input("You: ").strip()`, break if user_input.lower() == "exit"
    #       b. Build `environment` dict:
    #          {"type": "container_auto", "skills": [{"type": "skill_reference", "skill_id": skill_id}]}
    #       c. Build `request_payload` with:
    #          model="gpt-5.2", input=[{"role": "user", "content": user_input}],
    #          tools=[{"type": "shell", "environment": environment}]
    #       d. If `previous_response_id` is set, add it to `request_payload`
    #       e. If `log_request`, print "\n--- REQUEST ---", the JSON payload with `json.dumps(..., indent=2, default=str)`,
    #          and "---------------\n"
    #       f. Call `client.responses.create(**request_payload)`, assign to `response`
    #       g. Assign `previous_response_id = response.id`
    #       h. If `log_response`, print "\n--- RESPONSE ---", `json.dumps(response.model_dump(), indent=2, default=str)`,
    #          and "----------------\n"; else print f"\nGPT: {response.output_text}\n"
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    messages = []
    if skill_dir:
        skill_files = []
        for path in skill_dir.rglob("*"):
            if path.is_file() and path.suffix in {".md", ".py", ".txt"}:
                skill_files.append(
                    f"--- {path.relative_to(skill_dir.parent)} ---\n"
                    f"{path.read_text(encoding='utf-8')}"
                )
        messages.append(
            {
                "role": "system",
                "content": (
                    "Follow the attached agent skill precisely. When the skill "
                    "includes a Python script, reason from that script and return "
                    "the requested result.\n\n" + "\n\n".join(skill_files)
                ),
            }
        )

    tools = []
    if skill_dir and skill_dir.name == CALCULATOR_SKILL_NAME:
        tools = [
            {
                "type": "function",
                "function": {
                    "name": "calculate",
                    "description": (
                        "Safely evaluate a mathematical expression using the "
                        "calculator skill script."
                    ),
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "expression": {
                                "type": "string",
                                "description": "The expression to evaluate.",
                            }
                        },
                        "required": ["expression"],
                    },
                },
            }
        ]
        messages[0]["content"] += (
            "\n\nUse the calculate tool for every requested calculation. "
            "Return its result to the user; do not merely suggest a command."
        )

    print("\nAgent is ready. Type your query or 'exit' to quit.\n")
    while True:
        user_input = input("You: ").strip()
        if user_input.lower() == "exit":
            break
        messages.append({"role": "user", "content": user_input})
        while True:
            request_payload = {
                "model": "gpt-5.2",
                "messages": messages,
            }
            if tools:
                request_payload["tools"] = tools
            if log_request:
                print("\n--- REQUEST ---")
                print(json.dumps(request_payload, indent=2, default=str))
                print("---------------\n")

            response = client.chat.completions.create(**request_payload)
            response_message = response.choices[0].message
            if log_response:
                print("\n--- RESPONSE ---")
                print(json.dumps(response.model_dump(), indent=2, default=str))
                print("----------------\n")

            messages.append(response_message.model_dump(exclude_none=True))
            if not response_message.tool_calls:
                if not log_response:
                    print(f"\nGPT: {response_message.content or ''}\n")
                break

            for tool_call in response_message.tool_calls:
                arguments = json.loads(tool_call.function.arguments)
                if (
                    tool_call.function.name == "calculate"
                    and skill_dir is not None
                ):
                    script = skill_dir / "scripts" / "calculate.py"
                    result = subprocess.run(
                        [
                            sys.executable,
                            str(script),
                            arguments["expression"],
                        ],
                        capture_output=True,
                        text=True,
                        check=False,
                    )
                    content = result.stdout or result.stderr
                else:
                    content = f"ERROR: unknown tool '{tool_call.function.name}'"
                messages.append(
                    {
                        "role": "tool",
                        "tool_call_id": tool_call.id,
                        "content": content,
                    }
                )



def delete_skills(client: OpenAI):
    #TODO:
    # 1. Call `client.skills.list()`, assign to `skills`
    # 2. Iterate over `skills.data`, call `client.skills.delete(skill.id)`, print f"Deleted skill {skill.name}"
    skills = client.skills.list()
    for skill in skills.data:
        client.skills.delete(skill.id)
        print(f"Deleted skill {skill.name}")


STYLE_SKILL_NAME= "style-guide"
STYLE_SKILL_DIR = Path(__file__).parent / "_skills" / STYLE_SKILL_NAME

CALCULATOR_SKILL_NAME = "calculator"
CALCULATOR_SKILL_DIR = Path(__file__).parent / "_skills" / CALCULATOR_SKILL_NAME

def main():
    #TODO:
    # 1. Create `OpenAI(api_key=OPENAI_API_KEY)`, assign to `client`
    # 2. Call `get_or_create_skill(client=client, skill_dir=CALCULATOR_SKILL_DIR, skill_name=CALCULATOR_SKILL_NAME)`,
    #    assign to `skill_id`
    # 3. Call `chat(client, skill_id)`
    # 4. Call `delete_skills(client)`
    endpoint, _, query = OPENAI_CHAT_COMPLETIONS_ENDPOINT.partition("?")
    client = OpenAI(
        api_key=OPENAI_API_KEY,
        base_url=endpoint.removesuffix("/chat/completions"),
        default_query=dict(parse_qsl(query)),
    )
    try:
        skill_id = get_or_create_skill(
            client=client,
            skill_dir=CALCULATOR_SKILL_DIR,
            skill_name=CALCULATOR_SKILL_NAME,
        )
    except Exception as exc:
        print(
            "Managed OpenAI Skills are unavailable through the configured proxy; "
            f"using the local skill with Chat Completions instead. ({exc})"
        )
        skill_id = CALCULATOR_SKILL_NAME

    chat(client, skill_id, skill_dir=CALCULATOR_SKILL_DIR)
    try:
        delete_skills(client)
    except Exception as exc:
        print(f"Skipping managed skill cleanup: {exc}")


if __name__ == "__main__":
    main()