# -*- coding: utf-8 -*-
# (c) 2024, Ansible Project
#
# This file is part of Ansible
#
# Ansible is free software: you can redistribute it and/or modify
# it under the terms of the GNU General Public License as published by
# the Free Software Foundation, either version 3 of the License, or
# (at your option) any later version.
#
# Ansible is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
# GNU General Public License for more details.
#
# You should have received a copy of the GNU General Public License
# along with Ansible.  If not, see <http://www.gnu.org/licenses/>.

"""
Tests for UnifiedTaskResult dict-like access methods.

These tests verify that:
1. UTR supports dict-style access (result['key'], result.get('key'))
2. UTR supports 'key in result' containment checks
3. UTR None fields can be accessed safely without KeyError
4. UTR can be used with dict.update() and merge_hash()
5. The as_result_dict() filtering behavior is preserved for serialization
"""

from __future__ import annotations

import unittest
from unittest.mock import MagicMock, patch


class TestUnifiedTaskResultDictAccess(unittest.TestCase):
    """Test dict-like access methods on UnifiedTaskResult."""

    def _make_utr(self, **kwargs):
        """Create a minimal UTR for testing."""
        from ansible._internal._task import UnifiedTaskResult

        mock_task = MagicMock()
        mock_task.action = "test_action"
        mock_task.async_val = None
        mock_task.no_log = None
        mock_task.register = None
        mock_task._uuid = "test-uuid-1234"

        mock_connection = MagicMock()
        mock_connection._remote_addr = "127.0.0.1"

        utr = UnifiedTaskResult(
            task=mock_task,
            connection=mock_connection,
            task_fields={},
            variables={},
            args={},
            dependent_names=[],
            resolved_warnings=[],
            result_data=kwargs.pop('result_data', {}),
            **kwargs
        )
        return utr

    def test_utr_getitem_existing_field(self):
        """Test result['key'] access for existing non-None fields."""
        utr = self._make_utr(failed=False, changed=True)
        self.assertEqual(utr['failed'], False)
        self.assertEqual(utr['changed'], True)

    def test_utr_getitem_none_field_returns_none(self):
        """Test result['key'] returns None for None fields, no KeyError.

        This is the fix for the original issue: as_result_dict() filters out None
        fields, but dict-style access on UTR should safely return None.
        """
        utr = self._make_utr(failed=None, changed=True)
        self.assertIsNone(utr['failed'])
        self.assertEqual(utr['changed'], True)

    def test_utr_getitem_result_data(self):
        """Test result['key'] access for keys in result_data."""
        utr = self._make_utr(result_data={'custom_key': 'custom_value', 'stat': {'exists': True}})
        self.assertEqual(utr['custom_key'], 'custom_value')
        self.assertEqual(utr['stat'], {'exists': True})

    def test_utr_getitem_missing_key_raises_key_error(self):
        """Test result['key'] raises KeyError for missing keys that don't exist."""
        utr = self._make_utr(changed=True)
        with self.assertRaises(KeyError):
            _ = utr['nonexistent_key']

    def test_utr_get_with_default(self):
        """Test result.get('key', default) returns default for missing/None keys."""
        utr = self._make_utr(failed=None, changed=True)
        self.assertIsNone(utr.get('failed'))
        self.assertEqual(utr.get('failed', False), False)
        self.assertEqual(utr.get('nonexistent', 'default'), 'default')

    def test_utr_get_without_default(self):
        """Test result.get('key') returns None for missing/None keys."""
        utr = self._make_utr(failed=None)
        self.assertIsNone(utr.get('failed'))
        self.assertIsNone(utr.get('nonexistent'))

    def test_utr_contains_existing_field(self):
        """Test 'key' in result returns True for existing fields (even None)."""
        utr = self._make_utr(failed=False, changed=True)
        self.assertIn('failed', utr)
        self.assertIn('changed', utr)

    def test_utr_contains_none_field(self):
        """Test 'key' in result returns True even for None fields."""
        utr = self._make_utr(failed=None)
        self.assertIn('failed', utr)

    def test_utr_contains_result_data(self):
        """Test 'key' in result returns True for keys in result_data."""
        utr = self._make_utr(result_data={'custom_key': 'value'})
        self.assertIn('custom_key', utr)

    def test_utr_contains_missing_key(self):
        """Test 'key' in result returns False for truly missing keys."""
        utr = self._make_utr(changed=True)
        self.assertNotIn('nonexistent', utr)

    def test_utr_keys_includes_none_fields(self):
        """Test result.keys() includes None-value fields (unlike as_result_dict)."""
        utr = self._make_utr(failed=None, changed=True, result_data={'custom': 'value'})
        keys = set(utr.keys())
        self.assertIn('failed', keys)  # None fields should be included now
        self.assertIn('changed', keys)
        self.assertIn('custom', keys)

    def test_utr_values_includes_none(self):
        """Test result.values() includes None values (unlike as_result_dict)."""
        utr = self._make_utr(failed=None, changed=True)
        values = list(utr.values())
        self.assertIn(None, values)
        self.assertIn(True, values)

    def test_utr_items_includes_none_fields(self):
        """Test result.items() includes None-value key-value pairs."""
        utr = self._make_utr(failed=None, changed=True)
        items = dict(utr.items())
        self.assertIsNone(items['failed'])
        self.assertTrue(items['changed'])

    def test_utr_update_compatibility(self):
        """Test that UTR can be used with dict.update()."""
        utr = self._make_utr(failed=False, changed=True, result_data={'custom': 'value'})
        result = {'existing': 'data'}
        result.update(utr)
        self.assertEqual(result['existing'], 'data')
        self.assertEqual(result['failed'], False)
        self.assertEqual(result['changed'], True)
        self.assertEqual(result['custom'], 'value')

    def test_utr_merge_hash_compatibility(self):
        """Test that UTR works with merge_hash function."""
        from ansible.utils.vars import merge_hash

        utr = self._make_utr(failed=False, changed=True, result_data={'custom': 'value'})
        result = {'existing': 'data'}
        merged = merge_hash(result, utr)
        self.assertEqual(merged['existing'], 'data')
        self.assertEqual(merged['failed'], False)
        self.assertEqual(merged['changed'], True)
        self.assertEqual(merged['custom'], 'value')


class TestUnifiedTaskResultToDict(unittest.TestCase):
    """Test to_dict() method preserves None values (for when dict is needed)."""

    def _make_utr(self, **kwargs):
        """Create a minimal UTR for testing."""
        from ansible._internal._task import UnifiedTaskResult

        mock_task = MagicMock()
        mock_task.action = "test_action"
        mock_task.async_val = None
        mock_task.no_log = None
        mock_task.register = None
        mock_task._uuid = "test-uuid-1234"

        mock_connection = MagicMock()
        mock_connection._remote_addr = "127.0.0.1"

        utr = UnifiedTaskResult(
            task=mock_task,
            connection=mock_connection,
            task_fields={},
            variables={},
            args={},
            dependent_names=[],
            resolved_warnings=[],
            result_data=kwargs.pop('result_data', {}),
            **kwargs
        )
        return utr

    def test_to_dict_preserves_none_values(self):
        """Test to_dict() includes None values unlike as_result_dict()."""
        utr = self._make_utr(failed=None, changed=False)

        result_dict = utr.to_dict()
        self.assertIsNone(result_dict['failed'])
        self.assertFalse(result_dict['changed'])

    def test_to_dict_differs_from_as_result_dict(self):
        """Test that to_dict() differs from as_result_dict() for None fields."""
        utr = self._make_utr(failed=None, changed=False)

        as_result = utr.as_result_dict(for_round_trip=True)
        to_dict_result = utr.to_dict()

        self.assertNotIn('failed', as_result)  # None filtered out for round-trip
        self.assertIn('failed', to_dict_result)  # None included for to_dict()


class TestActionPluginUTRHandling(unittest.TestCase):
    """Test that action plugins correctly handle UTR return type."""

    def _make_mock_utr(self, **kwargs):
        """Create a mock UTR that behaves like a real UTR for dict access."""
        from ansible._internal._task import UnifiedTaskResult

        mock_task = MagicMock()
        mock_task.action = "test_action"
        mock_task.async_val = None
        mock_task.no_log = None
        mock_task.register = None
        mock_task._uuid = "test-uuid-1234"

        mock_connection = MagicMock()
        mock_connection._remote_addr = "127.0.0.1"

        return UnifiedTaskResult(
            task=mock_task,
            connection=mock_connection,
            task_fields={},
            variables={},
            args={},
            dependent_names=[],
            resolved_warnings=[],
            **kwargs
        )

    def test_copy_action_module_result_update(self):
        """Test that copy action plugin can use result.update(UTR)."""
        utr = self._make_mock_utr(
            failed=False,
            changed=True,
            result_data={'checksum': 'abc123', 'path': '/tmp/file'}
        )

        result = {'dest': '/remote/path'}
        result.update(utr)

        self.assertEqual(result['dest'], '/remote/path')
        self.assertEqual(result['failed'], False)
        self.assertEqual(result['changed'], True)
        self.assertEqual(result['checksum'], 'abc123')

    def test_gather_facts_utr_attribute_access(self):
        """Test that gather_facts can access UTR attributes directly."""
        utr = self._make_mock_utr(
            failed=False,
            skipped=False,
            ansible_facts={'ansible_distribution': 'Ubuntu'},
            warnings=['warning1'],
            deprecations=['deprecation1'],
            result_data={}
        )

        self.assertFalse(utr.failed)
        self.assertFalse(utr.skipped)
        self.assertEqual(utr.ansible_facts, {'ansible_distribution': 'Ubuntu'})

    def test_uri_action_direct_utr_return(self):
        """Test that uri action plugin can return UTR directly."""
        from ansible.plugins.action.uri import ActionModule
        from ansible import constants as C

        # Set up minimal dependencies for action plugin
        mock_task = MagicMock()
        mock_task.async_val = None
        mock_task.delegate_to = None
        mock_task.vars = {}
        mock_task.args = {'src': '/dev/null', 'url': 'http://example.com'}

        mock_play_context = MagicMock()
        mock_connection = MagicMock()
        mock_shared_loader_obj = MagicMock()
        mock_templar = MagicMock()
        mock_loader = MagicMock()

        action = ActionModule(mock_task, mock_connection, mock_play_context, mock_loader, mock_templar, mock_shared_loader_obj)
        action._execute_module = MagicMock(
            return_value=self._make_mock_utr(failed=False, changed=True, result_data={'content': 'test'})
        )
        action._remove_tmp_path = MagicMock()
        action._find_needle = MagicMock(return_value='/dev/null')
        action._transfer_file = MagicMock()
        action._fixup_perms2 = MagicMock()

        result = action.run(task_vars={'ansible_connection': 'local'})

        # Verify the mock execute_module was called
        action._execute_module.assert_called()

    def test_unarchive_action_direct_utr_return(self):
        """Test that unarchive action plugin can return UTR directly."""
        from ansible.plugins.action.unarchive import ActionModule

        # Set up minimal dependencies for action plugin
        mock_task = MagicMock()
        mock_task.async_val = None
        mock_task.delegate_to = None
        mock_task.vars = {}
        mock_task.args = {'src': '/dev/null', 'dest': '/tmp'}

        mock_play_context = MagicMock()
        mock_connection = MagicMock()
        mock_shared_loader_obj = MagicMock()
        mock_templar = MagicMock()
        mock_loader = MagicMock()

        action = ActionModule(mock_task, mock_connection, mock_play_context, mock_loader, mock_templar, mock_shared_loader_obj)
        action._execute_module = MagicMock(
            return_value=self._make_mock_utr(failed=False, changed=True)
        )
        action._remove_tmp_path = MagicMock()
        action._remote_expand_user = MagicMock(return_value='/tmp')
        action._execute_remote_stat = MagicMock(return_value={'exists': True, 'isdir': True})

        result = action.run(task_vars={'ansible_connection': 'local'})

        # Verify the mock execute_module was called
        action._execute_module.assert_called()


if __name__ == '__main__':
    unittest.main()