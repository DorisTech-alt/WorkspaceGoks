import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import subagent_tasks


class FakeExecutor:
    def __init__(self):
        self.jobs = []

    def submit(self, fn, *args):
        self.jobs.append((fn, args))
        return object()

    def run_next(self):
        fn, args = self.jobs.pop(0)
        fn(*args)


class SubagentTaskBoardTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.file_patch = patch.object(subagent_tasks, "TASK_FILE", Path(self.temp.name) / "tasks.json")
        self.executor = FakeExecutor()
        self.executor_patch = patch.object(subagent_tasks, "_start_worker", self._queue_worker)
        self.file_patch.start()
        self.executor_patch.start()
        with subagent_tasks._LOCK:
            subagent_tasks._TASKS.clear()

    def _queue_worker(self, task_id, tool_funcs, tool_specs):
        self.executor.submit(subagent_tasks._run_task, task_id, tool_funcs, tool_specs)

    def tearDown(self):
        with subagent_tasks._LOCK:
            subagent_tasks._TASKS.clear()
        self.executor_patch.stop()
        self.file_patch.stop()
        self.temp.cleanup()

    def test_task_is_persisted_in_queued_state_and_listed_by_id(self):
        task = subagent_tasks.create_task("Review the app architecture and test plan.", "planner,tester")
        self.assertEqual(task["status"], "queued")
        self.assertEqual(task["progress"], {"finished": 0, "total": 2})
        self.assertEqual(subagent_tasks.list_tasks()[0]["id"], task["id"])
        saved = json.loads(subagent_tasks.TASK_FILE.read_text("utf-8"))
        self.assertEqual(saved[0]["id"], task["id"])

    def test_worker_publishes_per_role_progress_and_final_result(self):
        task = subagent_tasks.create_task("Review the app architecture and test plan.", "planner")
        def fake_run(task_text, roles, model_ref, tool_funcs, tool_specs, progress_callback=None):
            progress_callback({"event": "role_started", "role": "planner", "model": "test-model"})
            progress_callback({"event": "role_finished", "role": "planner", "result": {
                "role": "planner", "title": "Planner", "model": "test-model",
                "status": "completed", "result": "Verified recommendations.",
            }})
            return {
                "status": "completed", "roles_requested": ["planner"],
                "model_selection": "test-model", "parallel_limit": 1,
                "elapsed_seconds": 0.1, "completed": 1, "failed": 0,
                "results": [{
                    "role": "planner", "title": "Planner", "model": "test-model",
                    "status": "completed", "result": "Verified recommendations.",
                }],
                "execution_boundary": "Read-only specialists.",
            }
        with patch.object(subagent_tasks.subagents, "run_subagents", side_effect=fake_run):
            self.executor.run_next()
        result = subagent_tasks.get_task(task["id"])
        self.assertEqual(result["status"], "completed")
        self.assertEqual(result["progress"], {"finished": 1, "total": 1})
        self.assertEqual(result["results"][0]["result"], "Verified recommendations.")

    def test_partial_task_can_be_retried_as_a_new_task(self):
        task = subagent_tasks.create_task("Review the app architecture and test plan.", "planner")
        subagent_tasks._update(task["id"], lambda current: current.update({"status": "partial"}))
        retry = subagent_tasks.retry_task(task["id"])
        self.assertNotEqual(retry["id"], task["id"])
        self.assertEqual(retry["status"], "queued")
        self.assertEqual(retry["task"], task["task"])

    def test_active_tasks_are_marked_interrupted_after_restart(self):
        subagent_tasks.TASK_FILE.write_text(json.dumps([{
            "id": "old-run", "status": "running", "created_at": 1,
            "results": [{"role": "tester", "status": "running"}],
        }]), encoding="utf-8")
        loaded = subagent_tasks._load_unlocked()
        self.assertEqual(loaded["old-run"]["status"], "interrupted")
        self.assertEqual(loaded["old-run"]["results"][0]["status"], "interrupted")

    def test_task_queue_has_a_bounded_number_of_pending_runs(self):
        for index in range(subagent_tasks.MAX_PENDING_TASKS):
            subagent_tasks.create_task(
                "Review the app architecture and test plan " + str(index) + ".",
                "planner",
            )
        with self.assertRaisesRegex(ValueError, "queue is full"):
            subagent_tasks.create_task("Review another architecture and test plan.", "planner")

    def test_specialist_outputs_are_redacted_before_persistence(self):
        sample = {
            "result": 'The provider responded with api_key="private-provider-key" and Bearer tok_123456789012345.',
            "nested": ["AIza0123456789ABCDEFGHIJKLMNO1234567890"],
        }
        cleaned = subagent_tasks._redact_saved_value(sample)
        self.assertNotIn("private-provider-key", str(cleaned))
        self.assertNotIn("tok_123456789012345", str(cleaned))
        self.assertNotIn("AIza0123456789ABCDEFGHIJKLMNO1234567890", str(cleaned))
        self.assertIn("[REDACTED]", str(cleaned))

    def test_invalid_task_and_roles_are_rejected_before_queueing(self):
        with self.assertRaisesRegex(ValueError, "credential-like"):
            subagent_tasks.create_task('Use api_key="ghp_123456789012345678901234" safely.', "planner")
        with self.assertRaisesRegex(ValueError, "Unknown specialist"):
            subagent_tasks.create_task("Review the app architecture and test plan.", "unknown_role")
        self.assertEqual(self.executor.jobs, [])


if __name__ == "__main__":
    unittest.main()
