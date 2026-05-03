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
3. UTR None fields don't cause KeyError when using dict-style access
4. UTR can be used with dict.update()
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

    def test_utr_getitem_none_field_raises_key_error(self):
        """Test result['key'] raises KeyError for None fields.

        This is the core issue being addressed: as_result_dict() filters out
        None fields, so accessing them via dict-style access would raise KeyError.
        With __getitem__, we explicitly raise KeyError for None fields
        to match the as_result_dict() behavior.
        """
        utr = self._make_utr(failed=None, changed=True)
        with self.assertRaises(KeyError):
            _ = utr['failed']
        self.assertEqual(utr['changed'], True)

    def test_utr_getitem_result_data(self):
        """Test result['key'] access for keys in result_data."""
        utr = self._make_utr(result_data={'custom_key': 'custom_value', 'stat': {'exists': True}})
        self.assertEqual(utr['custom_key'], 'custom_value')
        self.assertEqual(utr['stat'], {'exists': True})

    def test_utr_getitem_missing_key_raises_key_error(self):
        """Test result['key'] raises KeyError for missing keys."""
        utr = self._make_utr(changed=True)
        with self.assertRaises(KeyError):
            _ = utr['nonexistent_key']

    def test_utr_get_with_default(self):
        """Test result.get('key', default) returns default for missing/None keys."""
        utr = self._make_utr(failed=None, changed=True)
        self.assertEqual(utr.get('failed', False), False)
        self.assertEqual(utr.get('nonexistent', 'default'), 'default')

    def test_utr_get_without_default(self):
        """Test result.get('key') returns None for missing/None keys."""
        utr = self._make_utr(failed=None)
        self.assertIsNone(utr.get('failed'))
        self.assertIsNone(utr.get('nonexistent'))

    def test_utr_contains_existing_field(self):
        """Test 'key' in result returns True for existing fields."""
        utr = self._make_utr(failed=False, changed=True)
        self.assertIn('failed', utr)
        self.assertIn('changed', utr)

    def test_utr_contains_none_field(self):
        """Test 'key' in result returns True even for None fields.

        This is important: we want 'key' in result to return True
        even if the value is None, so the containment check doesn't
        lose information.
        """
        utr = self._make_utr(failed=None)
        self.assertIn('failed', utr)

    def test_utr_contains_result_data(self):
        """Test 'key' in result returns True for keys in result_data."""
        utr = self._make_utr(result_data={'custom_key': 'value'})
        self.assertIn('custom_key', utr)

    def test_utr_contains_missing_key(self):
        """Test 'key' in result returns False for missing keys."""
        utr = self._make_utr(changed=True)
        self.assertNotIn('nonexistent', utr)

    def test_utr_keys(self):
        """Test result.keys() returns correct keys."""
        utr = self._make_utr(failed=False, changed=True, result_data={'custom': 'value'})
        keys = set(utr.keys())
        self.assertIn('failed', keys)
        self.assertIn('changed', keys)
        self.assertIn('custom', keys)
        self.assertNotIn('failed', keys)  # None fields are excluded from keys()

    def test_utr_keys_none_field_excluded(self):
        """Test result.keys() excludes None fields."""
        utr = self._make_utr(failed=None, changed=True)
        keys = set(utr.keys())
        self.assertNotIn('failed', keys)  # None values are excluded
        self.assertIn('changed', keys)

    def test_utr_values(self):
        """Test result.values() returns correct values."""
        utr = self._make_utr(failed=False, changed=True)
        values = list(utr.values())
        self.assertIn(False, values)
        self.assertIn(True, values)

    def test_utr_items(self):
        """Test result.items() returns correct key-value pairs."""
        utr = self._make_utr(failed=False, changed=True)
        items = dict(utr.items())
        self.assertEqual(items['failed'], False)
        self.assertEqual(items['changed'], True)

    def test_utr_update_compatibility(self):
        """Test that UTR can be used with dict.update().

        This verifies that result.update(UTR) works, which is used
        in action plugins like copy.py.
        """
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
    """Test to_dict() method preserves None values."""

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

        self.assertNotIn('failed', as_result)  # None filtered out
        self.assertIn('failed', to_dict_result)  # None included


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
        """Test that copy action plugin can use result.update(UTR).

        This tests the fix for the regression where result.update(module_return)
        was called without .to_dict() conversion.
        """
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


if __name__ == '__main__':
    unittest.main()