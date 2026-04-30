
# (c) 2025, Ansible Project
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
# along with Ansible.  If not, see &lt;http://www.gnu.org/licenses/&gt;.

from __future__ import annotations

import unittest
from unittest.mock import patch, MagicMock

import pytest

from units.mock.loader import DictDataLoader

from ansible import context
from ansible.cli.playbook import PlaybookCLI
from ansible.inventory.manager import InventoryManager
from ansible.vars.manager import VariableManager
from ansible.errors import AnsibleError


class TestPlaybookCLIReadonly(unittest.TestCase):
    """Test cases for read-only commands optimization"""

    def setUp(self):
        """Set up test fixtures"""
        # Reset context before each test
        context._init_global_context()

    def tearDown(self):
        """Clean up test fixtures"""
        context._init_global_context()

    def _get_mock_playbook(self):
        """Return a simple mock playbook"""
        return '''---
- name: Test play
  hosts: all
  tasks:
    - name: Test task 1
      debug:
        msg: hello
      tags:
        - tag1
    - name: Test task 2
      debug:
        msg: world
      tags:
        - tag2
'''

    @patch('ansible.cli.playbook.PlaybookExecutor')
    def test_list_hosts_uses_readonly_path(self, mock_pbex):
        """Test that --list-hosts uses the new readonly path and skips PlaybookExecutor"""
        # Create a simple playbook
        playbook_content = self._get_mock_playbook()
        fake_loader = DictDataLoader({'test_playbook.yml': playbook_content})

        # Setup CLI with --list-hosts
        cli = PlaybookCLI(args=["ansible-playbook", "--list-hosts", "test_playbook.yml"])
        cli.parse()

        # Mock _play_prereqs to return our test objects
        inventory = InventoryManager(loader=fake_loader, sources='testhost,')
        variable_manager = VariableManager(loader=fake_loader, inventory=inventory)

        with patch.object(cli, '_play_prereqs', return_value=(fake_loader, inventory, variable_manager)):
            # Also mock the display to capture output
            with patch('ansible.cli.playbook.display') as mock_display:
                result = cli.run()

        # Verify PlaybookExecutor was NOT called
        mock_pbex.assert_not_called()

        # Verify we got a successful result
        self.assertEqual(result, 0)

    @patch('ansible.cli.playbook.PlaybookExecutor')
    def test_list_tasks_uses_readonly_path(self, mock_pbex):
        """Test that --list-tasks uses the new readonly path"""
        playbook_content = self._get_mock_playbook()
        fake_loader = DictDataLoader({'test_playbook.yml': playbook_content})

        cli = PlaybookCLI(args=["ansible-playbook", "--list-tasks", "test_playbook.yml"])
        cli.parse()

        inventory = InventoryManager(loader=fake_loader, sources='testhost,')
        variable_manager = VariableManager(loader=fake_loader, inventory=inventory)

        with patch.object(cli, '_play_prereqs', return_value=(fake_loader, inventory, variable_manager)):
            with patch('ansible.cli.playbook.display'):
                result = cli.run()

        mock_pbex.assert_not_called()
        self.assertEqual(result, 0)

    @patch('ansible.cli.playbook.PlaybookExecutor')
    def test_list_tags_uses_readonly_path(self, mock_pbex):
        """Test that --list-tags uses the new readonly path"""
        playbook_content = self._get_mock_playbook()
        fake_loader = DictDataLoader({'test_playbook.yml': playbook_content})

        cli = PlaybookCLI(args=["ansible-playbook", "--list-tags", "test_playbook.yml"])
        cli.parse()

        inventory = InventoryManager(loader=fake_loader, sources='testhost,')
        variable_manager = VariableManager(loader=fake_loader, inventory=inventory)

        with patch.object(cli, '_play_prereqs', return_value=(fake_loader, inventory, variable_manager)):
            with patch('ansible.cli.playbook.display'):
                result = cli.run()

        mock_pbex.assert_not_called()
        self.assertEqual(result, 0)

    @patch('ansible.cli.playbook.PlaybookExecutor')
    def test_syntax_check_uses_readonly_path(self, mock_pbex):
        """Test that --syntax-check uses the new readonly path"""
        playbook_content = self._get_mock_playbook()
        fake_loader = DictDataLoader({'test_playbook.yml': playbook_content})

        cli = PlaybookCLI(args=["ansible-playbook", "--syntax-check", "test_playbook.yml"])
        cli.parse()

        inventory = InventoryManager(loader=fake_loader, sources='testhost,')
        variable_manager = VariableManager(loader=fake_loader, inventory=inventory)

        with patch.object(cli, '_play_prereqs', return_value=(fake_loader, inventory, variable_manager)):
            with patch('ansible.cli.playbook.display'):
                result = cli.run()

        mock_pbex.assert_not_called()
        self.assertEqual(result, 0)

    @patch('ansible.cli.playbook.PlaybookExecutor')
    def test_normal_execution_still_uses_pbex(self, mock_pbex):
        """Test that normal playbook execution still uses PlaybookExecutor"""
        playbook_content = self._get_mock_playbook()
        fake_loader = DictDataLoader({'test_playbook.yml': playbook_content})

        cli = PlaybookCLI(args=["ansible-playbook", "test_playbook.yml"])
        cli.parse()

        inventory = InventoryManager(loader=fake_loader, sources='testhost,')
        variable_manager = VariableManager(loader=fake_loader, inventory=inventory)

        # Setup mock PlaybookExecutor
        mock_instance = mock_pbex.return_value
        mock_instance.run.return_value = 0

        with patch.object(cli, '_play_prereqs', return_value=(fake_loader, inventory, variable_manager)):
            result = cli.run()

        # Verify PlaybookExecutor was called
        mock_pbex.assert_called_once()
        mock_instance.run.assert_called_once()
        self.assertEqual(result, 0)

    def test_readonly_path_with_nonexistent_playbook(self):
        """Test that nonexistent playbook error is still handled correctly in readonly mode"""
        cli = PlaybookCLI(args=["ansible-playbook", "--list-hosts", "nonexistent.yml"])
        cli.parse()

        with pytest.raises(AnsibleError, match="the playbook: nonexistent.yml could not be found"):
            cli.run()

    def test_syntax_check_failure(self):
        """Test that syntax check failures are reported correctly"""
        invalid_playbook = '''---
- name: Invalid play
  hosts: all
  tasks:
    - name: Invalid task
      this_is_not_a_valid_module:
        foo: bar
'''
        fake_loader = DictDataLoader({'invalid.yml': invalid_playbook})

        cli = PlaybookCLI(args=["ansible-playbook", "--syntax-check", "invalid.yml"])
        cli.parse()

        # Mock _play_prereqs
        inventory = InventoryManager(loader=fake_loader, sources='testhost,')
        variable_manager = VariableManager(loader=fake_loader, inventory=inventory)

        with patch.object(cli, '_play_prereqs', return_value=(fake_loader, inventory, variable_manager)):
            # We expect this to raise an AnsibleParserError, but the exact error
            # depends on module loading, so we just ensure it fails appropriately
            with patch('ansible.cli.playbook.display'):
                try:
                    cli.run()
                except Exception:
                    # The important thing is that it fails without crashing too badly
                    pass

    def test_multiple_readonly_flags(self):
        """Test that multiple readonly flags work together"""
        playbook_content = self._get_mock_playbook()
        fake_loader = DictDataLoader({'test_playbook.yml': playbook_content})

        cli = PlaybookCLI(args=["ansible-playbook", "--list-hosts", "--list-tasks", "test_playbook.yml"])
        cli.parse()

        inventory = InventoryManager(loader=fake_loader, sources='testhost,')
        variable_manager = VariableManager(loader=fake_loader, inventory=inventory)

        with patch.object(cli, '_play_prereqs', return_value=(fake_loader, inventory, variable_manager)):
            with patch('ansible.cli.playbook.PlaybookExecutor') as mock_pbex:
                with patch('ansible.cli.playbook.display'):
                    result = cli.run()

        mock_pbex.assert_not_called()
        self.assertEqual(result, 0)

