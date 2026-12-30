import importlib.util
import json
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).parents[1] / "skills/skill-usage/scripts/skill_usage.py"
spec = importlib.util.spec_from_file_location("skill_usage", SCRIPT)
skill_usage = importlib.util.module_from_spec(spec)
spec.loader.exec_module(skill_usage)


def call(id, skill):
    return {"type": "assistant", "message": {"content": [
        {"type": "tool_use", "id": id, "name": "Skill", "input": {"skill": skill}}]}}


def user(uuid, prompt, content, **extra):
    return {"type": "user", "uuid": uuid, "promptId": prompt, "message": {"content": content}, **extra}


def write(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(map(json.dumps, rows)) + '\n{"cortada', encoding="utf-8")


class SkillUsageTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = Path(tmp.name)

    def test_claude_code(self):
        path = self.dir / "s.jsonl"
        write(path, [
            call("1", "a:uno"),
            {"type": "call-started", "toolUseId": "1", "name": "Skill", "input": {"skill": "a:uno"}},
            call("1", "a:uno"),  # misma llamada repetida
            call("2", "a:uno"),
            call("3", "dos"),
            user("u3", "p0", [{"type": "tool_result", "tool_use_id": "3", "is_error": True}]),
            call("4", "cortada"),
            user("u6", "p0", [{"type": "tool_result", "tool_use_id": "4", "is_error": True}]),
            {"type": "attachment", "attachment": {"type": "invoked_skills", "skills": [{"name": "cortada"}]}},
            user("u1", "p2", "<command-name>/model</command-name>"),  # mismo promptId que /a:uno
            user("u2", "p2", "<command-message>a:uno</command-message>\n<command-name>/a:uno</command-name>"),
            user("m2", "p2", [{"type": "text", "text": "Base directory for this skill: /x"}], isMeta=True),
            user("u5", "p5", "<command-name>/comando</command-name>"),
            user("m5", "p5", [{"type": "text", "text": "Base directory for this skill: /x"}],
                 isMeta=True, sourceToolUseID="2"),
            user("u4", "p4", "explica <command-name>/falsa</command-name>"),
        ])
        write(self.dir / "s/subagents/agent-1.jsonl", [call("9", "tres")])
        usage, failed, is_cursor = skill_usage.count(path)
        self.assertEqual(usage, {"a:uno": {"agente": 2, "usuario": 1}, "tres": {"subagente": 1},
                                 "cortada": {"agente": 1}})
        self.assertEqual((failed, is_cursor), (1, False))
        table = skill_usage.render(path, usage, failed, is_cursor)
        self.assertIn("| 1 | `a:uno` | ████████████ | **3** | agente 2 · usuario 1 |", table)

    def test_cursor(self):
        path = self.dir / "agent-transcripts/s/s.jsonl"
        write(path, [{"role": "assistant", "message": {"content": [
            {"type": "tool_use", "name": "Read", "input": {"path": p}}
            for p in ("C:\\k\\uno\\SKILL.md", "/k/uno/SKILL.md", "/k/otro.md")]}}])
        self.assertEqual(skill_usage.count(path), ({"uno": {"agente": 2}}, 0, True))

    def test_empty(self):
        path = self.dir / "s.jsonl"
        write(path, [])
        self.assertIn("ninguna skill", skill_usage.render(path, *skill_usage.count(path)))


if __name__ == "__main__":
    unittest.main()
