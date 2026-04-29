# Copyright: (c) 2024, Ansible Project
# GNU General Public License v3.0+ (see COPYING or https://www.gnu.org/licenses/gpl-3.0.txt)

from __future__ import annotations

import os
import tempfile
import unittest

from units.mock.loader import DictDataLoader

from ansible import context
from ansible.cli.playbook import PlaybookCLI
from ansible.inventory.manager import InventoryManager
from ansible.vars.manager import VariableManager


class TestPlaybookCLIReadOnly(unittest.TestCase):
    """Test cases for read-only commands optimization"""

    def setUp(self):
        # Create a temporary playbook for testing
        self.playbook_content = '''
- name: Test Playbook
  hosts: all
  gather_facts: false
  tasks:
    - name: Test Task 1
      debug:
        msg: Hello World
      tags:
        - test
        - hello
    
    - name: Test Task 2
      debug:
        msg: Goodbye World
      tags:
        - test
        - goodbye
'''
        with tempfile.NamedTemporaryFile(mode='w', suffix='.yml', delete=False) as f:
            f.write(self.playbook_content)
            self.playbook_path = f.name
        
        # Create a temporary inventory file
        with tempfile.NamedTemporaryFile(mode='w', suffix='.ini', delete=False) as f:
            f.write('[all]\nlocalhost\n')
            self.inventory_path = f.name

    def tearDown(self):
        os.unlink(self.playbook_path)
        os.unlink(self.inventory_path)

    def test_list_hosts_flag(self):
        """Test that --list-hosts is recognized as read-only"""
        cli = PlaybookCLI(args=["ansible-playbook", "--list-hosts", "-i", self.inventory_path, self.playbook_path])
        cli.parse()
        
        self.assertTrue(context.CLIARGS['listhosts'])
        self.assertFalse(context.CLIARGS['listtasks'])
        self.assertFalse(context.CLIARGS['listtags'])
        self.assertFalse(context.CLIARGS['syntax'])

    def test_list_tasks_flag(self):
        """Test that --list-tasks is recognized as read-only"""
        cli = PlaybookCLI(args=["ansible-playbook", "--list-tasks", "-i", self.inventory_path, self.playbook_path])
        cli.parse()
        
        self.assertFalse(context.CLIARGS['listhosts'])
        self.assertTrue(context.CLIARGS['listtasks'])
        self.assertFalse(context.CLIARGS['listtags'])
        self.assertFalse(context.CLIARGS['syntax'])

    def test_list_tags_flag(self):
        """Test that --list-tags is recognized as read-only"""
        cli = PlaybookCLI(args=["ansible-playbook", "--list-tags", "-i", self.inventory_path, self.playbook_path])
        cli.parse()
        
        self.assertFalse(context.CLIARGS['listhosts'])
        self.assertFalse(context.CLIARGS['listtasks'])
        self.assertTrue(context.CLIARGS['listtags'])
        self.assertFalse(context.CLIARGS['syntax'])

    def test_syntax_check_flag(self):
        """Test that --syntax-check is recognized as read-only"""
        cli = PlaybookCLI(args=["ansible-playbook", "--syntax-check", "-i", self.inventory_path, self.playbook_path])
        cli.parse()
        
        self.assertFalse(context.CLIARGS['listhosts'])
        self.assertFalse(context.CLIARGS['listtasks'])
        self.assertFalse(context.CLIARGS['listtags'])
        self.assertTrue(context.CLIARGS['syntax'])

    def test_normal_run_is_not_read_only(self):
        """Test that normal playbook run is not marked as read-only"""
        cli = PlaybookCLI(args=["ansible-playbook", "-i", self.inventory_path, self.playbook_path])
        cli.parse()
        
        self.assertFalse(context.CLIARGS['listhosts'])
        self.assertFalse(context.CLIARGS['listtasks'])
        self.assertFalse(context.CLIARGS['listtags'])
        self.assertFalse(context.CLIARGS['syntax'])


if __name__ == '__main__':
    unittest.main()
