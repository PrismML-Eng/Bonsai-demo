import importlib.util
import os
import unittest
from pathlib import Path
from unittest import mock


ROOT = Path(__file__).resolve().parents[1]
SEED_PATH = ROOT / "scripts" / "openwebui" / "seed_openwebui.py"


def _load_seed_module(mcp_ids=""):
    spec = importlib.util.spec_from_file_location("seed_openwebui_test", SEED_PATH)
    module = importlib.util.module_from_spec(spec)
    with mock.patch.dict(os.environ, {"BONSAI_CODE_INTERPRETER_ON": "1", "BONSAI_MCP_IDS": mcp_ids}):
        spec.loader.exec_module(module)
    return module


class _ApiRecorder:
    def __init__(self):
        self.calls = []

    def request(self, method, path, payload=None, timeout=15):
        self.calls.append((method, path, payload))
        return {}


class SeedOpenWebUITests(unittest.TestCase):
    def test_model_disables_openwebui_citation_rewrite(self):
        seed = _load_seed_module()
        api = _ApiRecorder()

        seed.seed_model(
            api,
            "Ternary-Bonsai-27B-Q2_0.gguf",
            vision=True,
            native_tools=True,
            backend="llama.cpp",
        )

        payload = next(
            payload
            for method, path, payload in api.calls
            if method == "POST" and path.startswith("/api/v1/models/model/update")
        )
        self.assertIs(payload["meta"]["capabilities"]["citations"], False)


    def test_new_model_keeps_every_mcp_server_opt_in(self):
        for connected in ("huggingface,deepwiki",
                          "huggingface,deepwiki,parallel",
                          "huggingface,deepwiki,brave"):
            seed = _load_seed_module(connected)
            api = _ApiRecorder()
            seed.seed_model(api, "Bonsai-27B", False, True, "llama.cpp")
            payload = next(p for method, _, p in api.calls if method == "POST")
            self.assertEqual(payload["meta"]["toolIds"], seed.TOOL_IDS)

    def test_saved_search_empty_selection_and_permissions_survive_reseeding(self):
        for saved in ([], ["server:mcp:parallel"], ["custom_tool"]):
            seed = _load_seed_module("huggingface,deepwiki,parallel")
            api = _ApiRecorder()
            original_request = api.request

            def request(method, path, payload=None, timeout=15):
                if method == "GET":
                    return {"meta": {"toolIds": saved}, "access_grants": []}
                return original_request(method, path, payload, timeout)

            api.request = request
            seed.seed_model(api, "Bonsai-27B", False, True, "llama.cpp")
            payload = next(p for method, _, p in api.calls if method == "POST")
            self.assertEqual(payload["meta"]["toolIds"], saved)
            self.assertEqual(payload["access_grants"], [])

    def test_no_mcp_server_is_attached_by_default(self):
        seed = _load_seed_module("huggingface,deepwiki,parallel")
        self.assertEqual(seed.DEFAULT_MCP_TOOL_IDS, [])

    def test_prompt_is_generic_bounded_and_date_aware(self):
        seed = _load_seed_module()
        prompt = seed.SYSTEM_PROMPT

        self.assertIn("{{CURRENT_DATE}}", prompt)
        self.assertIn("inside Open WebUI", prompt)
        self.assertIn("Respect requested date ranges", prompt)
        self.assertIn("exclusive end dates", prompt)
        self.assertIn("Plan enough to verify the answer", prompt)
        self.assertIn("later events cannot be its cause", prompt)
        self.assertIn("only when the user explicitly requests Python or a chart", prompt)
        self.assertIn("Never create a plot unless explicitly requested", prompt)
        self.assertIn("okay to inspect its help or signature", prompt)
        self.assertIn("never repeat unchanged failing code", prompt)
        self.assertIn("attaches plots displayed by execute_code", prompt)
        self.assertIn("never copy, invent, or modify internal", prompt)
        self.assertIn("without a references section", prompt)
        self.assertNotIn("yfinance", prompt)
        self.assertNotIn("![Output Image]", prompt)
        self.assertNotIn("January 1, 2026", prompt)
        self.assertNotIn("Cite each source", prompt)
        self.assertNotIn("[Title](URL)", prompt)

    def test_repo_owned_code_tool_is_attached_when_jupyter_is_on(self):
        seed = _load_seed_module()

        self.assertIn("python_code", seed.TOOL_IDS)
        tool = next(item for item in seed.TOOLS if item[0] == "python_code")
        self.assertEqual(tool[2], "tool_code_interpreter.py")

    def test_27b_uses_precise_thinking_sampling(self):
        seed = _load_seed_module()

        params = seed._model_params("Ternary-Bonsai-27B-Q2_0.gguf")

        self.assertEqual(params["temperature"], 0.6)
        self.assertEqual(params["top_p"], 0.95)
        self.assertEqual(params["top_k"], 20)

    def test_bonsai2_uses_model_card_sampling(self):
        seed = _load_seed_module()

        for model_id in ("Ternary-Bonsai-2-27B-PQ2_0.gguf", "Ternary-Bonsai-2-27B-mlx-2bit"):
            params = seed._model_params(model_id)

            self.assertEqual(params["temperature"], 1.0)
            self.assertEqual(params["top_p"], 0.95)
            self.assertEqual(params["top_k"], 20)
            self.assertEqual(params["min_p"], 0.05)

    def test_seed_model_quotes_model_id_in_query_params(self):
        seed = _load_seed_module()
        api = _ApiRecorder()
        model_id = "/Users/me/My Models/Bonsai 27B & v2#1.gguf"

        seed.seed_model(api, model_id, vision=False, native_tools=True, backend="llama.cpp")

        expected_id = "/Users/me/My%20Models/Bonsai%2027B%20%26%20v2%231.gguf"
        self.assertEqual(api.calls[0][0], "GET")
        self.assertEqual(api.calls[0][1], f"/api/v1/models/model?id={expected_id}")
        self.assertEqual(api.calls[1][0], "POST")
        self.assertEqual(api.calls[1][1], f"/api/v1/models/model/update?id={expected_id}")


if __name__ == "__main__":
    unittest.main()
