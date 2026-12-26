import asyncio
import unittest
from unittest.mock import AsyncMock, patch

import server


class TaskDecisionTests(unittest.IsolatedAsyncioTestCase):
    async def test_only_one_explicit_decision_is_accepted(self):
        future = asyncio.get_running_loop().create_future()
        request = AsyncMock()
        with patch.object(server, 'pending', {'task': future}):
            request.json.return_value = {'id': 'task', 'approved': 'false'}
            self.assertEqual((await server.approve(request)).status_code, 400)
            self.assertFalse(future.done())
            request.json.return_value = {'id': 'task', 'approved': False}
            self.assertTrue((await server.approve(request))['ok'])
            self.assertIs(future.result(), False)
            request.json.return_value = {'id': 'task', 'approved': True}
            self.assertEqual((await server.approve(request)).status_code, 409)
            self.assertIs(future.result(), False)
