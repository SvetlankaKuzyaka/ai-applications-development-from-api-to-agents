import asyncio
import sys
import xml.etree.ElementTree as ET
from pathlib import Path
from urllib.parse import parse_qsl

from openai import OpenAI

from commons.constants import OPENAI_API_KEY, OPENAI_CHAT_COMPLETIONS_ENDPOINT
from commons.models.message import Message
from commons.models.role import Role
from t12_skills.custom.agent import T12Agent
from t12_skills.custom.tools.base import BaseTool
from t12_skills.custom.models import SkillMetadata, load_skills
from t12_skills.custom.tools.py_interpreter.python_code_interpreter_tool import PythonCodeInterpreterTool
from t12_skills.custom.tools.skills.read_skill_tool import ReadSkillTool

SKILLS_DIR = Path(__file__).parent / "_skills"
MCP_URL = "http://localhost:8050/mcp"
MCP_TOOL_NAME = "execute_code"

def _build_available_skills_xml(skills: list[SkillMetadata]) -> str:
    #TODO:
    # 1. Create XML root element: `root = ET.Element("available_skills")`
    # 2. For each `skill` in `skills`:
    #       a. Create sub-element: `el = ET.SubElement(root, "skill", attrib={"name": skill.name})`
    #       b. Add `<description>` sub-element with text `skill.description`
    #       c. If `skill.license`, add `<license>` sub-element with text `skill.license`
    #       d. If `skill.compatibility`, add `<compatibility>` sub-element with text `skill.compatibility`
    #       e. If `skill.metadata`, add `<metadata>` sub-element and for each k, v in its items
    #          add a child sub-element with tag=k and text=str(v)
    #       f. If `skill.allowed_tools`, add `<allowed-tools>` sub-element with text " ".join(skill.allowed_tools)
    # 3. Call `ET.indent(root, space="  ")`
    # 4. Return `ET.tostring(root, encoding="unicode")`
    root = ET.Element("available_skills")
    for skill in skills:
        el = ET.SubElement(root, "skill", attrib={"name": skill.name})
        ET.SubElement(el, "description").text = skill.description
        if skill.license:
            ET.SubElement(el, "license").text = skill.license
        if skill.compatibility:
            ET.SubElement(el, "compatibility").text = skill.compatibility
        if skill.metadata:
            metadata = ET.SubElement(el, "metadata")
            for key, value in skill.metadata.items():
                ET.SubElement(metadata, key).text = str(value)
        if skill.allowed_tools:
            ET.SubElement(el, "allowed-tools").text = " ".join(skill.allowed_tools)

    ET.indent(root, space="  ")
    return ET.tostring(root, encoding="unicode")


def build_system_prompt(skills: list[SkillMetadata]) -> str:
    #TODO:
    # 1. Call `_build_available_skills_xml(skills)` and embed in an f-string system prompt that:
    #    - Declares the agent as "an AI assistant with access to agent skills"
    #    - Embeds the available skills XML
    #    - Explains the "How to use skills" workflow:
    #      * Call `read_skill` with the skill's SKILL.md path to load its full instructions
    #      * Follow the instructions in the loaded SKILL.md precisely
    #      * If instructions reference additional files, read them using `read_skill`
    #      * If the skill requires running a Python script, execute it with `{MCP_TOOL_NAME}`
    #    - Ends with "Always read the relevant SKILL.md before performing the task."
    # 2. Return the prompt string
    available_skills = _build_available_skills_xml(skills)
    return f"""You are an AI assistant with access to agent skills.

Available skills:
{available_skills}

How to use skills:
1. Call `read_skill` with the skill's SKILL.md path to load its full instructions.
2. Follow the instructions in the loaded SKILL.md precisely.
3. If the instructions reference additional files, read them using `read_skill`.
4. If the skill requires running a Python script, execute it with `{MCP_TOOL_NAME}`.

Always read the relevant SKILL.md before performing the task."""


async def main():
    #TODO:
    # 1. Call `load_skills(SKILLS_DIR)`, assign to `skills`
    # 2. If not skills, print f"ERROR: no valid skills found in {SKILLS_DIR}" and return
    # 3. Print f"Loaded {len(skills)} skill(s): {[s.name for s in skills]}"
    # 4. Call `build_system_prompt(skills)`, assign to `system_prompt`;
    #    print f"📄 System prompt: \n {system_prompt}"
    # 5. Create `messages: list[Message] = [Message(role=Role.SYSTEM, content=system_prompt)]`
    # 6. Create `tools: list[BaseTool] = [ReadSkillTool(skills_dir=SKILLS_DIR), await PythonCodeInterpreterTool.create(mcp_url=MCP_URL, tool_name=MCP_TOOL_NAME, skills_dir=SKILLS_DIR)]`
    # 7. Create `agent = T12Agent(client=OpenAI(api_key=OPENAI_API_KEY), model="gpt-5.2", tools=tools)`
    # 8. Start while True loop: read input with `input("➡️: ").strip()`, break on "exit",
    #    append `Message(role=Role.USER, content=user_input)` to `messages`,
    #    await `agent.chat_completion(messages=messages, log_messages=True)`, assign to `assistant_message`,
    #    append `assistant_message` to `messages`
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    skills = load_skills(SKILLS_DIR)
    if not skills:
        print(f"ERROR: no valid skills found in {SKILLS_DIR}")
        return

    print(f"Loaded {len(skills)} skill(s): {[s.name for s in skills]}")
    system_prompt = build_system_prompt(skills)
    print(f"📄 System prompt: \n {system_prompt}")
    messages: list[Message] = [
        Message(role=Role.SYSTEM, content=system_prompt)
    ]
    code_interpreter = await PythonCodeInterpreterTool.create(
        mcp_url=MCP_URL,
        tool_name=MCP_TOOL_NAME,
        skills_dir=SKILLS_DIR,
    )
    tools: list[BaseTool] = [
        ReadSkillTool(skills_dir=SKILLS_DIR),
        code_interpreter,
    ]

    endpoint, _, query = OPENAI_CHAT_COMPLETIONS_ENDPOINT.partition("?")
    client = OpenAI(
        api_key=OPENAI_API_KEY,
        base_url=endpoint.removesuffix("/chat/completions"),
        default_query=dict(parse_qsl(query)),
    )
    agent = T12Agent(client=client, model="gpt-5.2", tools=tools)

    try:
        while True:
            user_input = input("➡️: ").strip()
            if user_input.lower() == "exit":
                break
            messages.append(Message(role=Role.USER, content=user_input))
            assistant_message = await agent.chat_completion(
                messages=messages, log_messages=True
            )
            messages.append(assistant_message)
    finally:
        await code_interpreter.close()


if __name__ == "__main__":
    asyncio.run(main())
